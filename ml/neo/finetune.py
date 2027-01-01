"""Fine-tuning of a vision transformer (package M3-P1, plan in docs/27_piano_M3_P1.md).

    neo-finetune timing                        # a few training steps per recipe, nothing saved
    neo-finetune search --recipe last_blocks   # choose learning rate and epochs (hours)

Two recipes, both on top of the frozen backbones of ``neo/backbones.py``:

    last_blocks   the last 4 transformer blocks and the final norm are trained
    lora          every original weight stays fixed; each attention layer gets a
                  small learned correction of rank 8 (Hu et al., ICLR 2022)

The classifier is linear, on the class token and the mean of the patch tokens
side by side. It starts from the logistic regression fitted on the frozen
vectors, so before the first step the model *is* the frozen baseline and every
later difference comes from fine-tuning.

Class imbalance is handled as in ``LogitAdjustedLogistic``: training with the
true class frequencies, then ``log(prior)`` is subtracted at prediction.

The learning rate and the number of epochs are chosen on one fifth of the
*training* part, held out by lesion. Validation and test are never read here.
"""

from __future__ import annotations

import argparse
import json
import time
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from PIL import Image
from sklearn.metrics import balanced_accuracy_score
from sklearn.model_selection import StratifiedGroupKFold
from torchvision import transforms

from neo import backbones, paths
from neo import device as devices
from neo.baseline import RESULTS_DIR, load_parts
from neo.heads import DEFAULT_FOLDS, DEFAULT_SEED
from neo.probes import LogitAdjustedLogistic, balanced_log_loss

RECIPES = ("last_blocks", "lora")
LEARNING_RATES = {"last_blocks": (1e-5, 3e-5, 1e-4), "lora": (1e-4, 3e-4, 1e-3)}
MAX_EPOCHS = 10
TRAINED_BLOCKS = 4
LORA_RANK = 8
WEIGHT_DECAY = 0.05
HEAD_LEARNING_RATE = 1e-4
HEAD_C = 0.01  # best C of logistic_la on class token + patch mean (package P4d)
WARMUP_SHARE = 0.05  # share of the steps in which the learning rate grows from zero
GRADIENT_CLIP = 1.0
BATCH_SIZE = 16  # 32 is no faster on the Mac and LoRA then needs 15 GB of memory


class LoRALinear(torch.nn.Module):
    """A fixed linear layer plus a learned low-rank correction ``up(down(x))``.

    ``up`` starts at zero, so at the beginning the layer gives its original output.
    """

    def __init__(self, base: torch.nn.Linear, rank: int = LORA_RANK, alpha: float | None = None):
        super().__init__()
        self.base = base
        self.down = torch.nn.Linear(base.in_features, rank, bias=False)
        self.up = torch.nn.Linear(rank, base.out_features, bias=False)
        self.scale = (alpha if alpha is not None else rank) / rank
        torch.nn.init.kaiming_uniform_(self.down.weight, a=5**0.5)
        torch.nn.init.zeros_(self.up.weight)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.base(x) + self.scale * self.up(self.down(x))


def apply_recipe(backbone: torch.nn.Module, recipe: str) -> None:
    """Mark (or add) the weights of the backbone that will be trained; all others stay fixed."""
    if recipe not in RECIPES:
        raise ValueError(f"Unknown recipe '{recipe}'. Available: {list(RECIPES)}")
    for parameter in backbone.parameters():
        parameter.requires_grad = False
    if recipe == "last_blocks":
        for module in (*backbone.blocks[-TRAINED_BLOCKS:], backbone.norm):
            for parameter in module.parameters():
                parameter.requires_grad = True
    else:
        for block in backbone.blocks:
            block.attn.qkv = LoRALinear(block.attn.qkv)


class FineTunedClassifier(torch.nn.Module):
    """Backbone + linear head on class token and patch mean, with logit adjustment."""

    def __init__(self, backbone: torch.nn.Module, classes: list[str]):
        super().__init__()
        self.backbone = backbone
        self.classes = list(classes)
        size = 2 * backbone.num_features
        self.head = torch.nn.Linear(size, len(self.classes))
        # Set from the frozen logistic regression; fixed during training.
        self.register_buffer("mean", torch.zeros(size))
        self.register_buffer("scale", torch.ones(size))
        self.register_buffer("log_prior", torch.zeros(len(self.classes)))

    def start_from(self, logistic: LogitAdjustedLogistic) -> None:
        """Copy the logistic regression fitted on the frozen vectors into the head."""
        if list(logistic.classes_) != self.classes:
            raise ValueError("The logistic regression has other classes than the model.")
        scaler, regression = logistic.model_[0], logistic.model_[-1]
        with torch.no_grad():
            for target, values in (
                (self.mean, scaler.mean_),
                (self.scale, scaler.scale_),
                (self.log_prior, logistic.log_prior_),
                (self.head.weight, regression.coef_),
                (self.head.bias, regression.intercept_),
            ):
                target.copy_(torch.as_tensor(np.asarray(values), dtype=torch.float32))

    def forward(self, images: torch.Tensor) -> torch.Tensor:
        """Scores before the logit adjustment: these go into the training loss."""
        tokens = self.backbone.forward_features(images)
        patches = tokens[:, self.backbone.num_prefix_tokens :]
        vector = torch.cat([tokens[:, 0], patches.mean(dim=1)], dim=1).float()
        return self.head((vector - self.mean) / self.scale)

    def probabilities(self, images: torch.Tensor) -> torch.Tensor:
        return torch.softmax(self(images).float() - self.log_prior, dim=1)

    def trained_parameters(self) -> int:
        return sum(p.numel() for p in self.parameters() if p.requires_grad)


class QuarterTurn:
    """Rotate by 0, 90, 180 or 270 degrees: a lesion has no natural "up"."""

    def __call__(self, image: Image.Image) -> Image.Image:
        return image.rotate(90 * int(torch.randint(4, (1,))))


def training_transform(backbone: torch.nn.Module) -> transforms.Compose:
    """Random views of a training image. Hue is untouched: colour is a clinical sign."""
    config = backbone.pretrained_cfg
    return transforms.Compose(
        [
            transforms.RandomResizedCrop(
                backbones.INPUT_SIZE,
                scale=(0.7, 1.0),
                ratio=(0.9, 1.1),
                interpolation=transforms.InterpolationMode.BICUBIC,
            ),
            transforms.RandomHorizontalFlip(),
            transforms.RandomVerticalFlip(),
            QuarterTurn(),
            transforms.ColorJitter(brightness=0.1, contrast=0.1, saturation=0.1),
            transforms.ToTensor(),
            transforms.Normalize(mean=config["mean"], std=config["std"]),
        ]
    )


def image_batches(files: list[Path], transform, batch_size: int) -> Iterator[torch.Tensor]:
    """Batches of prepared images; the next batch is read while the device computes."""

    def load(path: Path) -> torch.Tensor:
        with Image.open(path) as image:
            return transform(image.convert("RGB"))

    groups = [files[i : i + batch_size] for i in range(0, len(files), batch_size)]
    with ThreadPoolExecutor(8) as pool:
        waiting = [pool.submit(load, f) for f in groups[0]] if groups else []
        for number in range(len(groups)):
            current = waiting
            following = groups[number + 1] if number + 1 < len(groups) else []
            waiting = [pool.submit(load, f) for f in following]
            yield torch.stack([job.result() for job in current])


@dataclass
class Settings:
    backbone: str = "panderm_large"
    recipe: str = "last_blocks"
    learning_rate: float = 3e-5
    epochs: int = MAX_EPOCHS
    batch_size: int = BATCH_SIZE
    seed: int = DEFAULT_SEED

    @property
    def name(self) -> str:
        return f"{self.backbone}_{self.recipe}_lr{self.learning_rate:g}_seed{self.seed}"


def make_model(
    settings: Settings, vectors: np.ndarray, diagnosis: np.ndarray, pretrained: bool = True
) -> FineTunedClassifier:
    """Frozen backbone + logistic head fitted on ``vectors`` (class token + patch mean)."""
    torch.manual_seed(settings.seed)
    backbone = backbones.build(settings.backbone, pretrained=pretrained)
    apply_recipe(backbone, settings.recipe)
    logistic = LogitAdjustedLogistic(C=HEAD_C).fit(vectors, diagnosis)
    model = FineTunedClassifier(backbone, [str(c) for c in logistic.classes_])
    model.start_from(logistic)
    return model


def make_optimiser(model: FineTunedClassifier, settings: Settings, steps: int):
    """AdamW with a short warm-up and a cosine decay; the head has its own learning rate."""
    body = [p for p in model.backbone.parameters() if p.requires_grad]
    optimiser = torch.optim.AdamW(
        [
            {"params": body, "lr": settings.learning_rate},
            {"params": list(model.head.parameters()), "lr": HEAD_LEARNING_RATE},
        ],
        weight_decay=WEIGHT_DECAY,
    )
    warmup = max(1, round(WARMUP_SHARE * steps))

    def factor(step: int) -> float:
        if step < warmup:
            return (step + 1) / warmup
        return 0.5 * (1 + np.cos(np.pi * (step - warmup) / max(1, steps - warmup)))

    return optimiser, torch.optim.lr_scheduler.LambdaLR(optimiser, factor)


def train_step(model, optimiser, schedule, images, targets) -> float:
    optimiser.zero_grad(set_to_none=True)
    loss = torch.nn.functional.cross_entropy(model(images), targets)
    loss.backward()
    trained = [p for p in model.parameters() if p.requires_grad]
    torch.nn.utils.clip_grad_norm_(trained, GRADIENT_CLIP)
    optimiser.step()
    schedule.step()
    value = float(loss.detach())
    if not np.isfinite(value):
        raise FloatingPointError("The training loss is not finite: stopping this run.")
    return value


def predict(model, files: list[Path], device: torch.device, batch_size: int) -> np.ndarray:
    """Class probabilities, with the same centred crop as the frozen baselines."""
    model.eval()
    prepare = backbones.preprocess(model.backbone)
    with torch.inference_mode():
        parts = [
            model.probabilities(batch.to(device)).cpu()
            for batch in image_batches(files, prepare, batch_size)
        ]
    return torch.cat(parts).numpy()


def inner_split(frame: pd.DataFrame, seed: int = DEFAULT_SEED) -> tuple[np.ndarray, np.ndarray]:
    """Rows of ``frame`` used to train and the fifth held out, by lesion.

    ``frame`` must hold the training part only. The fifth is the first fold of
    the same splitter used to tune the heads of package P4d.
    """
    if set(frame["split"]) != {"train"}:
        raise ValueError("The inner split must be made inside the training part only.")
    splitter = StratifiedGroupKFold(n_splits=DEFAULT_FOLDS, shuffle=True, random_state=seed)
    return next(splitter.split(frame, frame["diagnosis"], groups=frame["lesion_id"]))


def fit(
    model: FineTunedClassifier,
    settings: Settings,
    files: list[Path],
    diagnosis: np.ndarray,
    device: torch.device,
    held_out: tuple[list[Path], np.ndarray] | None = None,
    stop_after: int | None = None,
) -> list[dict]:
    """Train the model in place. With ``held_out`` it is measured before and after each epoch.

    ``stop_after`` ends the training after that many epochs, while the learning
    rate still follows the decay planned for ``settings.epochs``.
    """
    last = settings.epochs if stop_after is None else stop_after
    if not 1 <= last <= settings.epochs:
        raise ValueError(f"Cannot stop after epoch {last} of {settings.epochs}.")
    model.to(device)
    targets = torch.as_tensor([model.classes.index(d) for d in diagnosis])
    per_epoch = -(-len(files) // settings.batch_size)
    steps = per_epoch * settings.epochs
    optimiser, schedule = make_optimiser(model, settings, steps)
    steps = per_epoch * last  # the steps really done, for the progress line
    transform = training_transform(model.backbone)
    generator = np.random.default_rng(settings.seed)
    torch.manual_seed(settings.seed)
    history: list[dict] = []

    def measure(epoch: int, loss: float) -> None:
        row = {**asdict(settings), "epoch": epoch, "training_loss": loss}
        if held_out is not None:
            probabilities = predict(model, held_out[0], device, settings.batch_size)
            guess = np.array(model.classes)[probabilities.argmax(axis=1)]
            row["balanced_log_loss"] = balanced_log_loss(held_out[1], probabilities, model.classes)
            row["balanced_accuracy"] = balanced_accuracy_score(held_out[1], guess)
            print(
                f"  epoch {epoch}: held-out balanced log-loss {row['balanced_log_loss']:.4f}, "
                f"balanced accuracy {row['balanced_accuracy']:.4f}",
                flush=True,
            )
        history.append(row)

    if held_out is not None:
        measure(0, float("nan"))
    began, done = time.perf_counter(), 0
    for epoch in range(1, last + 1):
        model.train()
        order = generator.permutation(len(files))
        losses = []
        batches = image_batches([files[i] for i in order], transform, settings.batch_size)
        for number, images in enumerate(batches):
            rows = order[number * settings.batch_size : (number + 1) * settings.batch_size]
            loss = train_step(
                model, optimiser, schedule, images.to(device), targets[rows].to(device)
            )
            losses.append(loss)
            done += 1
            if done % 25 == 0 or done == steps:
                left = (time.perf_counter() - began) / done * (steps - done) / 60
                print(
                    f"  [{100 * done / steps:3.0f}%] epoch {epoch}/{last}, "
                    f"loss {np.mean(losses[-25:]):.3f}, about {left:.0f} min left",
                    flush=True,
                )
        measure(epoch, float(np.mean(losses)))
    return history


def _training_part(source: str, backbone: str) -> tuple[pd.DataFrame, np.ndarray]:
    """Training rows and their frozen vectors (class token + patch mean)."""
    frame = load_parts(source)
    vectors = backbones.cached_tokens(backbone, frame.drop(columns=["split"]), source)
    train = (frame["split"] == "train").to_numpy()
    return frame[train].reset_index(drop=True), vectors[train]


def search(source: str, backbone: str, recipe: str, device: torch.device) -> pd.DataFrame:
    """Try every learning rate of a recipe on the inner split; finished runs are kept."""
    frame, vectors = _training_part(source, backbone)
    files = [paths.data_dir() / f for f in frame["file"]]
    diagnosis = frame["diagnosis"].to_numpy()
    fitted, held = inner_split(frame)
    folder = paths.subdir("finetuning", create=True) / "search"
    folder.mkdir(exist_ok=True)
    tables = []
    for number, rate in enumerate(LEARNING_RATES[recipe], start=1):
        settings = Settings(backbone=backbone, recipe=recipe, learning_rate=rate)
        done = folder / f"{source}_{settings.name}.json"
        print(f"{settings.name} ({number}/{len(LEARNING_RATES[recipe])})", flush=True)
        if done.is_file():
            print("  already done, read from disk", flush=True)
            history = json.loads(done.read_text())
        else:
            model = make_model(settings, vectors[fitted], diagnosis[fitted])
            history = fit(
                model,
                settings,
                [files[i] for i in fitted],
                diagnosis[fitted],
                device,
                held_out=([files[i] for i in held], diagnosis[held]),
            )
            done.write_text(json.dumps(history, indent=1))
            del model
            if device.type == "mps":
                torch.mps.empty_cache()
        tables.append(pd.DataFrame(history))
    return pd.concat(tables, ignore_index=True)


def _wait(device: torch.device) -> None:
    if device.type == "mps":
        torch.mps.synchronize()
    elif device.type == "cuda":
        torch.cuda.synchronize()


def timing(
    source: str, backbone: str, recipe: str, device: torch.device, steps: int, batch_size: int
) -> dict:
    """Seconds per training image and per predicted image, from a short run.

    The first five steps are not counted: the device compiles its programs there.
    """
    frame, vectors = _training_part(source, backbone)
    settings = Settings(backbone, recipe, LEARNING_RATES[recipe][1], batch_size=batch_size)
    model = make_model(settings, vectors, frame["diagnosis"].to_numpy()).to(device)
    skipped = 5
    generator = np.random.default_rng(settings.seed)
    rows = generator.choice(len(frame), (steps + skipped) * batch_size, replace=False)
    files = [paths.data_dir() / f for f in frame["file"].to_numpy()[rows]]
    targets = torch.as_tensor([model.classes.index(d) for d in frame["diagnosis"].to_numpy()[rows]])
    optimiser, schedule = make_optimiser(model, settings, steps + skipped)
    transform = training_transform(model.backbone)
    model.train()
    began = 0.0
    for number, images in enumerate(image_batches(files, transform, batch_size)):
        if number == skipped:
            _wait(device)
            began = time.perf_counter()
        part = targets[number * batch_size : (number + 1) * batch_size]
        train_step(model, optimiser, schedule, images.to(device), part.to(device))
    _wait(device)
    training = (time.perf_counter() - began) / (steps * batch_size)
    memory = torch.mps.driver_allocated_memory() / 1e9 if device.type == "mps" else float("nan")
    predict(model, files[: 2 * batch_size], device, batch_size)  # warm-up
    began = time.perf_counter()
    counted = files[: steps * batch_size]
    predict(model, counted, device, batch_size)
    prediction = (time.perf_counter() - began) / len(counted)
    return {
        "backbone": backbone,
        "recipe": recipe,
        "device": device.type,
        "batch_size": batch_size,
        "images_timed": steps * batch_size,
        "trained_parameters": model.trained_parameters(),
        "train_seconds_per_image": round(training, 4),
        "predict_seconds_per_image": round(prediction, 4),
        "memory_gb": round(memory, 1),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("action", choices=["timing", "search"])
    parser.add_argument("--source", default="ham10000")
    parser.add_argument(
        "--backbone", default="panderm_large", choices=["panderm_large", "dinov2_vitl14"]
    )
    parser.add_argument("--recipe", choices=[*RECIPES, "both"], default="both")
    parser.add_argument("--device", default="auto", choices=devices.CHOICES)
    parser.add_argument("--steps", type=int, default=20, help="timing: training steps counted")
    parser.add_argument("--batch-size", type=int, default=BATCH_SIZE, help="timing only")
    arguments = parser.parse_args(argv)
    device = devices.select_device(arguments.device)
    recipes = RECIPES if arguments.recipe == "both" else (arguments.recipe,)
    RESULTS_DIR.mkdir(exist_ok=True)
    for recipe in recipes:
        if arguments.action == "timing":
            row = timing(
                arguments.source,
                arguments.backbone,
                recipe,
                device,
                arguments.steps,
                arguments.batch_size,
            )
            print(json.dumps(row), flush=True)
        else:
            table = search(arguments.source, arguments.backbone, recipe, device)
            out = (
                RESULTS_DIR
                / f"finetune_search_{arguments.source}_{arguments.backbone}_{recipe}.csv"
            )
            table.to_csv(out, index=False)
            best = table[table["epoch"] > 0].sort_values("balanced_log_loss").iloc[0]
            print(
                f"Best: learning rate {best['learning_rate']:g}, epoch {best['epoch']:.0f}, "
                f"balanced log-loss {best['balanced_log_loss']:.4f}. Table: {out.name}"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
