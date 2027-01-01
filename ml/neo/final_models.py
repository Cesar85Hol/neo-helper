"""Final models of package M3-P1 and the choice among them (plan: docs/27_piano_M3_P1.md).

    neo-final frozen                            # candidates A and B, and frozen DINOv2 (minutes)
    neo-final train                             # PanDerm, both recipes, three seeds (hours)
    neo-final train --backbone dinov2_vitl14    # DINOv2, recipe that won on validation (hours)
    neo-final compare                           # tables and the selection rule (minutes)

Each model is trained on the whole HAM10000 training part with the learning
rate and the epoch chosen by ``neo-finetune search``. It then predicts two sets:

    validation   HAM10000 validation part
    isic2018     official test set of ISIC 2018 Task 3, used only to confirm

The HAM10000 test part is never predicted here. Weights and predictions stay in
the data folder: modified PanDerm weights must not be shared (CC BY-NC-ND).
A model whose files are all on disk is not trained again.
"""

from __future__ import annotations

import argparse
import gc
import json
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from neo import backbones, finetune, head_study, metrics, paths, probes
from neo import device as devices
from neo.baseline import RESULTS_DIR, load_parts
from neo.data import registry

SOURCE, CONFIRMATION = "ham10000", "isic2018_test"
SETS = ("validation", "isic2018")
SEEDS = (2026, 2027, 2028)  # the first decides, the others show the spread
# Learning rate and last epoch, from ml/results/finetune_search_*.csv.
CHOSEN = {"last_blocks": (1e-5, 1), "lora": (3e-4, 3)}
REFERENCE, ATTENTIVE = "panderm_large_frozen_logistic_la", "panderm_large_frozen_attentive_reg"
FREE_REFERENCE = "dinov2_vitl14_frozen_logistic_la"
NEEDED_SHARE = 0.95
ALLOWED_AUC_LOSS = 0.01


# --- Data and files ------------------------------------------------------------


def load_sets() -> tuple[pd.DataFrame, dict[str, pd.DataFrame]]:
    """The whole HAM10000 registry with its parts, and the two sets to predict."""
    everything = load_parts(SOURCE)
    validation = everything[everything["split"] == "val"].reset_index(drop=True)
    return everything, {"validation": validation, "isic2018": registry.load(CONFIRMATION)}


def predictions_file(name: str, which: str) -> Path:
    folder = paths.subdir("predictions", create=True) / "m3p1"
    folder.mkdir(exist_ok=True)
    return folder / f"{name}_{which}.csv"


def weights_file(name: str) -> Path:
    folder = paths.subdir("finetuning", create=True) / "final"
    folder.mkdir(exist_ok=True)
    return folder / f"{name}.pt"


def save_predictions(name: str, which: str, frame: pd.DataFrame, probabilities, classes) -> None:
    table = pd.DataFrame(probabilities, columns=[f"p_{c}" for c in classes])
    table.insert(0, "uid", frame["uid"].to_numpy())
    table.to_csv(predictions_file(name, which), index=False)


def read_predictions(name: str, which: str, frame: pd.DataFrame) -> tuple[np.ndarray, list[str]]:
    table = pd.read_csv(predictions_file(name, which))
    if table["uid"].tolist() != frame["uid"].tolist():
        raise ValueError(f"The predictions of {name} on {which} list other images.")
    columns = [c for c in table.columns if c.startswith("p_")]
    return table[columns].to_numpy(), [c[2:] for c in columns]


def has_predictions(name: str) -> bool:
    return all(predictions_file(name, which).is_file() for which in SETS)


def release_memory() -> None:
    gc.collect()
    if torch.backends.mps.is_available():
        torch.mps.empty_cache()


# --- Frozen candidates -----------------------------------------------------------


def chosen_head_settings(backbone: str, head: str) -> dict:
    """Settings chosen in package M2-P4d by cross-validation."""
    table = pd.read_csv(RESULTS_DIR / f"heads_{SOURCE}_settings.csv")
    row = table[(table["backbone"] == backbone) & (table["head"] == head)]
    return json.loads(row["settings"].iloc[0])


def frozen_logistic(name: str, backbone: str, everything, sets, device) -> None:
    """``logistic_la`` on the class token, trained again with the settings of M2."""
    vectors = backbones.cached_vectors(backbone, everything.drop(columns=["split"]), SOURCE)
    train = (everything["split"] == "train").to_numpy()
    build = probes.get_probe("logistic_la").build
    model = build(**chosen_head_settings(backbone, "logistic_la"))
    model.fit(vectors[train], everything.loc[train, "diagnosis"].to_numpy())
    other = backbones.cached_vectors(backbone, sets["isic2018"], CONFIRMATION, device, True)
    inputs = {"validation": vectors[(everything["split"] == "val").to_numpy()], "isic2018": other}
    for which in SETS:
        save_predictions(
            name, which, sets[which], model.predict_proba(inputs[which]), model.classes_
        )


def frozen_attentive(name: str, backbone: str, everything, sets, device) -> None:
    """``attentive_reg`` on all the tokens, trained again with the settings of M2."""
    train = (everything["split"] == "train").to_numpy()
    valid = (everything["split"] == "val").to_numpy()
    settings = chosen_head_settings(f"{backbone}+tokens", "attentive_reg")
    extras = probes.FINAL_EXTRAS["attentive_reg"]
    backbones.cached_tokens(backbone, sets["isic2018"], CONFIRMATION, device, True, True)
    release_memory()
    tokens = head_study.load_token_set(backbone, everything, SOURCE)
    model = probes.get_probe("attentive_reg").build(**settings, **extras)
    model.fit(tokens[train], everything.loc[train, "diagnosis"].to_numpy())
    save_predictions(
        name,
        "validation",
        sets["validation"],
        model.predict_proba(tokens[valid]),
        model.classes_,
    )
    del tokens
    release_memory()
    other = probes.TokenSet.from_array(backbones.load_tokens(backbone, CONFIRMATION), device)
    save_predictions(name, "isic2018", sets["isic2018"], model.predict_proba(other), model.classes_)


def frozen(device: torch.device) -> None:
    everything, sets = load_sets()
    jobs = (
        (REFERENCE, "panderm_large", frozen_logistic),
        (ATTENTIVE, "panderm_large", frozen_attentive),
        (FREE_REFERENCE, "dinov2_vitl14", frozen_logistic),
    )
    for name, backbone, run in jobs:
        if has_predictions(name):
            print(f"{name}: already done", flush=True)
            continue
        print(f"{name}: training the head and predicting", flush=True)
        run(name, backbone, everything, sets, device)
        release_memory()


# --- Fine-tuned models -----------------------------------------------------------


def final_settings(backbone: str, recipe: str, seed: int) -> finetune.Settings:
    return finetune.Settings(
        backbone=backbone, recipe=recipe, learning_rate=CHOSEN[recipe][0], seed=seed
    )


def save_weights(model: finetune.FineTunedClassifier, settings, file: Path) -> None:
    """Keep only what differs from the original backbone: trained weights and fixed buffers."""
    trained = {n for n, p in model.named_parameters() if p.requires_grad}
    kept = trained | {"mean", "scale", "log_prior"}
    state = {n: t.detach().cpu().clone() for n, t in model.state_dict().items() if n in kept}
    torch.save({"settings": asdict(settings), "classes": model.classes, "state": state}, file)


def load_weights(file: Path, backbone: torch.nn.Module | None = None):
    """Rebuild a saved model on top of the original backbone weights."""
    saved = torch.load(file, map_location="cpu", weights_only=True)
    settings = finetune.Settings(**saved["settings"])
    backbone = backbones.build(settings.backbone) if backbone is None else backbone
    finetune.apply_recipe(backbone, settings.recipe)
    model = finetune.FineTunedClassifier(backbone, saved["classes"])
    found = model.load_state_dict(saved["state"], strict=False)
    trained = {n for n, p in model.named_parameters() if p.requires_grad}
    if found.unexpected_keys or trained & set(found.missing_keys):
        raise ValueError(f"{file.name} does not fit the recipe '{settings.recipe}'.")
    return model.eval(), settings


def train_one(settings: finetune.Settings, everything, sets, device) -> None:
    """Train on the whole training part, save the weights, predict both sets."""
    if has_predictions(settings.name) and weights_file(settings.name).is_file():
        print(f"{settings.name}: already done", flush=True)
        return
    print(settings.name, flush=True)
    vectors = backbones.cached_tokens(settings.backbone, everything.drop(columns=["split"]), SOURCE)
    train = (everything["split"] == "train").to_numpy()
    diagnosis = everything.loc[train, "diagnosis"].to_numpy()
    root = paths.data_dir()
    model = finetune.make_model(settings, vectors[train], diagnosis)
    finetune.fit(
        model,
        settings,
        [root / f for f in everything.loc[train, "file"]],
        diagnosis,
        device,
        stop_after=CHOSEN[settings.recipe][1],
    )
    save_weights(model, settings, weights_file(settings.name))
    for which, frame in sets.items():
        files = [root / f for f in frame["file"]]
        found = finetune.predict(model, files, device, settings.batch_size)
        save_predictions(settings.name, which, frame, found, model.classes)
    del model
    release_memory()


def best_recipe(backbone: str, frame: pd.DataFrame) -> str:
    """Recipe with the higher balanced accuracy on validation, first seed only."""

    def score(recipe: str) -> float:
        name = final_settings(backbone, recipe, SEEDS[0]).name
        found, classes = read_predictions(name, "validation", frame)
        return metrics.point_metrics(frame["diagnosis"].to_numpy(), found, classes)[
            "balanced_accuracy"
        ]

    return max(finetune.RECIPES, key=score)


def train(backbone: str, device: torch.device) -> None:
    everything, sets = load_sets()
    if backbone == "panderm_large":
        recipes = finetune.RECIPES
    else:
        recipes = (best_recipe("panderm_large", sets["validation"]),)
        print(f"Recipe that won with PanDerm on validation: {recipes[0]}", flush=True)
    for recipe in recipes:
        for seed in SEEDS:
            train_one(final_settings(backbone, recipe, seed), everything, sets, device)


# --- Comparison and rule -----------------------------------------------------------


def decide(paired: pd.DataFrame, fine_tuned: str) -> dict:
    """Apply points 2-4 of the rule written in the plan before any result.

    ``paired`` has one row per set, metric and pair (columns ``a``, ``b``,
    ``set``, ``metric``, ``difference``, ``share_a_better``).
    """

    def row(a: str, b: str, which: str, metric: str) -> pd.Series:
        found = paired[
            (paired["a"] == a)
            & (paired["b"] == b)
            & (paired["set"] == which)
            & (paired["metric"] == metric)
        ]
        if len(found) != 1:
            raise ValueError(f"Expected one row for {a} vs {b}, {which}, {metric}.")
        return found.iloc[0]

    attentive = row(ATTENTIVE, REFERENCE, "isic2018", "balanced_accuracy")["share_a_better"]
    best_frozen = ATTENTIVE if attentive >= NEEDED_SHARE else REFERENCE
    checks = {}
    for which in SETS:
        ahead = row(fine_tuned, best_frozen, which, "balanced_accuracy")["share_a_better"]
        loss = -row(fine_tuned, best_frozen, which, "malignant_auc")["difference"]
        checks[f"{which}_ahead"] = bool(ahead >= NEEDED_SHARE)
        checks[f"{which}_auc_kept"] = bool(loss <= ALLOWED_AUC_LOSS)
    chosen = fine_tuned if all(checks.values()) else best_frozen
    return {"frozen": best_frozen, "fine_tuned": fine_tuned, **checks, "chosen": chosen}


def measure(name: str, which: str, frame, probabilities, classes, rounds: int) -> list[dict]:
    diagnosis, lesions = frame["diagnosis"].to_numpy(), frame["lesion_id"].to_numpy()
    values = metrics.evaluate(diagnosis, probabilities, classes, lesions, rounds=rounds)
    loss = probes.balanced_log_loss(diagnosis, probabilities, classes)
    rows = [{"model": name, "set": which, "metric": m, **v} for m, v in values.items()]
    return [*rows, {"model": name, "set": which, "metric": "balanced_log_loss", "value": loss}]


def compare(rounds: int) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Measure every model on disk, then the paired differences the rule needs."""
    _, sets = load_sets()
    first, tables, classes = {}, [], []
    groups = [[REFERENCE], [ATTENTIVE], [FREE_REFERENCE]]
    for backbone in ("panderm_large", "dinov2_vitl14"):
        for recipe in finetune.RECIPES:
            names = [final_settings(backbone, recipe, s).name for s in SEEDS]
            if all(has_predictions(n) for n in names):
                groups.append(names)
                first[backbone, recipe] = names[0]
    found = {}
    for names in groups:
        for which, frame in sets.items():
            for name in names:
                found[name, which], classes = read_predictions(name, which, frame)
                tables += measure(name, which, frame, found[name, which], classes, rounds)
            if len(names) > 1:  # reported, but it does not decide
                mean = np.mean([found[n, which] for n in names], axis=0)
                label = names[0].rsplit("_seed", 1)[0] + "_mean_of_seeds"
                tables += measure(label, which, frame, mean, classes, rounds)
    pairs = [(ATTENTIVE, REFERENCE), (FREE_REFERENCE, REFERENCE)]
    for (backbone, _), name in first.items():
        pairs += [(name, REFERENCE), (name, ATTENTIVE)]
        if backbone == "dinov2_vitl14":
            pairs.append((name, FREE_REFERENCE))
    differences = []
    for a, b in pairs:
        for which, frame in sets.items():
            result = metrics.paired_difference(
                frame["diagnosis"].to_numpy(),
                found[a, which],
                found[b, which],
                classes,
                frame["lesion_id"].to_numpy(),
                rounds=rounds,
            )
            differences += [
                {"a": a, "b": b, "set": which, "metric": m, **v} for m, v in result.items()
            ]
    paired = pd.DataFrame(differences)
    recipe = best_recipe("panderm_large", sets["validation"])
    return pd.DataFrame(tables), paired, decide(paired, first["panderm_large", recipe])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("action", choices=["frozen", "train", "compare"])
    parser.add_argument(
        "--backbone", default="panderm_large", choices=["panderm_large", "dinov2_vitl14"]
    )
    parser.add_argument("--device", default="auto", choices=devices.CHOICES)
    parser.add_argument("--bootstrap", type=int, default=metrics.DEFAULT_BOOTSTRAP)
    arguments = parser.parse_args(argv)
    device = devices.select_device(arguments.device)
    if arguments.action == "frozen":
        frozen(device)
    elif arguments.action == "train":
        train(arguments.backbone, device)
    else:
        table, paired, verdict = compare(arguments.bootstrap)
        table.to_csv(RESULTS_DIR / "final_models_metrics.csv", index=False)
        paired.to_csv(RESULTS_DIR / "final_models_paired.csv", index=False)
        (RESULTS_DIR / "final_models_choice.json").write_text(json.dumps(verdict, indent=2) + "\n")
        shown = ["balanced_accuracy", "malignant_auc", "balanced_log_loss"]
        print(table[table["metric"].isin(shown)].round(4).to_string(index=False))
        print(paired[paired["metric"].isin(shown)].round(4).to_string(index=False))
        print(json.dumps(verdict, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
