"""Frozen backbones: pre-trained image models that turn an image into a vector.

A backbone is used as it is ("frozen"): its weights never change. Only a small
classifier (the "head") is trained on the vectors it produces (package P4).

Every backbone is loaded from weights downloaded and verified by
``neo-data download <key>`` (see ``neo/data/sources.py``), never from an
automatic cache, so the exact file is always known.

All backbones see the same picture: the shorter side resized to 224 pixels
with bicubic interpolation, then a centred 224 x 224 crop. Only the colour
normalisation (mean and standard deviation) follows each model's own
training, because a model expects the colours it was trained with.
"""

from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import timm
import torch
from PIL import Image
from torchvision import transforms

from neo import device as devices
from neo import panderm, paths
from neo.data.sources import SOURCES

INPUT_SIZE = 224


def print_progress(done: int, total: int, began: float) -> None:
    """One line such as ``  [ 42%] 4200 / 10015 images, about 3 min left``."""
    elapsed = time.perf_counter() - began
    left = elapsed / done * (total - done) if done else 0.0
    print(
        f"  [{100 * done / total:3.0f}%] {done} / {total} images, about {left / 60:.0f} min left",
        flush=True,
    )


@dataclass(frozen=True)
class Backbone:
    """One frozen backbone and where its weights come from."""

    key: str  # same key as the catalogue entry of its weights
    timm_name: str
    family: str  # "cnn" (convolutional network) or "vit" (vision transformer)
    pretraining: str  # what the model learned from
    patch: int | None = None  # side of an image patch in pixels (vision transformers only)
    weights_name: str = "model.safetensors"  # file name of the weights in the catalogue
    loader: str = "timm"  # "timm": weights in timm format; "panderm": see neo/panderm.py


BACKBONES: dict[str, Backbone] = {
    b.key: b
    for b in (
        Backbone("resnet50_in1k", "resnet50.a1_in1k", "cnn", "ImageNet-1k, supervised"),
        Backbone(
            "vit_base_in21k",
            "vit_base_patch16_224.augreg2_in21k_ft_in1k",
            "vit",
            "ImageNet-21k then ImageNet-1k, supervised",
            patch=16,
        ),
        Backbone(
            "dinov2_vitl14",
            "vit_large_patch14_dinov2.lvd142m",
            "vit",
            "LVD-142M, self-supervised (no labels)",
            patch=14,
        ),
        Backbone(
            "panderm_large",
            panderm.TIMM_NAME,
            "vit",
            "2.1 million skin images in 4 modalities, self-supervised (masked image modelling)",
            patch=16,
            weights_name=panderm.WEIGHTS_NAME,
            loader="panderm",
        ),
    )
}


# Backbones that do not run in this (PyTorch) environment. Their vectors are
# computed elsewhere and saved in embeddings/ in the same format; the heads read
# them like any other backbone. Derm Foundation is a TensorFlow model: its
# vectors come from ml/tf/embed_derm_foundation.py, in the environment
# ~/.venvs/neo-helper-tf (package P4c).
EXTERNAL_BACKBONES: dict[str, Backbone] = {
    b.key: b
    for b in (
        Backbone(
            "derm_foundation",
            "",
            "cnn",
            "web image-text pairs, then supervised on clinical skin images (BiT-M ResNet101x3)",
            loader="tensorflow",
        ),
    )
}
EXTERNAL_COMMANDS = {
    "derm_foundation": 'UV_PROJECT_ENVIRONMENT="$HOME/.venvs/neo-helper-tf" uv run --project ml/tf '
    "python ml/tf/embed_derm_foundation.py {source}",
}


def all_keys() -> list[str]:
    """Every backbone whose vectors the heads can read, PyTorch and external."""
    return sorted({*BACKBONES, *EXTERNAL_BACKBONES})


def get_backbone(key: str) -> Backbone:
    if key in EXTERNAL_BACKBONES:
        return EXTERNAL_BACKBONES[key]
    if key not in BACKBONES:
        raise ValueError(f"Unknown backbone '{key}'. Available: {all_keys()}")
    return BACKBONES[key]


def weights_file(key: str) -> Path:
    """Where ``neo-data download <key> --yes`` puts the weights."""
    source = SOURCES[key]
    return paths.subdir(source.folder) / key / get_backbone(key).weights_name


def build(key: str, pretrained: bool = True) -> torch.nn.Module:
    """Create the backbone without its classification layer, in evaluation mode.

    With ``pretrained=False`` the weights are random: useful only for tests
    and to describe the architecture without downloading anything.
    """
    backbone = get_backbone(key)
    if backbone.loader == "tensorflow":
        raise ValueError(f"'{key}' is a TensorFlow model: its vectors come from ml/tf/.")
    options: dict = {"num_classes": 0}  # no classifier: the model returns a vector
    if backbone.family == "vit":
        # Vision transformers are built for 224 pixels; timm adapts the
        # position embeddings when the weights were trained at another size.
        options["img_size"] = INPUT_SIZE
    if backbone.loader == "panderm":
        options.update(panderm.TIMM_OPTIONS)
    file = weights_file(key) if pretrained else None
    if file is not None and not file.is_file():
        raise FileNotFoundError(
            f"Weights of '{key}' not found in {file.parent}. "
            f"Get them with: neo-data download {key} --yes"
        )
    if file is not None and backbone.loader == "timm":
        options["pretrained_cfg_overlay"] = {"file": str(file)}
        model = timm.create_model(backbone.timm_name, pretrained=True, **options)
    else:
        model = timm.create_model(backbone.timm_name, pretrained=False, **options)
        if file is not None:  # PanDerm: translate the authors' checkpoint (neo/panderm.py)
            panderm.load_into(model, file)
    for parameter in model.parameters():
        parameter.requires_grad = False  # frozen: the weights never change
    return model.eval()


def preprocess(model: torch.nn.Module) -> transforms.Compose:
    """Turn a PIL image into the tensor the backbone expects."""
    config = model.pretrained_cfg
    return transforms.Compose(
        [
            transforms.Resize(INPUT_SIZE, interpolation=transforms.InterpolationMode.BICUBIC),
            transforms.CenterCrop(INPUT_SIZE),
            transforms.ToTensor(),
            transforms.Normalize(mean=config["mean"], std=config["std"]),
        ]
    )


def describe(key: str, model: torch.nn.Module) -> dict:
    """Facts about the architecture: size of the vector, number of blocks, parameters."""
    backbone = get_backbone(key)
    facts = {
        "key": key,
        "timm_name": backbone.timm_name,
        "family": backbone.family,
        "pretraining": backbone.pretraining,
        "input_size": INPUT_SIZE,
        "vector_size": int(model.num_features),
        "parameters": int(sum(p.numel() for p in model.parameters())),
        "mean": list(model.pretrained_cfg["mean"]),
        "std": list(model.pretrained_cfg["std"]),
    }
    if backbone.family == "vit":
        side = INPUT_SIZE // backbone.patch
        facts.update(
            {
                "patch": backbone.patch,
                "patches": side * side,
                "blocks": len(model.blocks),
                "heads": model.blocks[0].attn.num_heads,
            }
        )
    else:
        stages = [len(getattr(model, f"layer{i}")) for i in range(1, 5)]
        facts.update({"stages": stages, "blocks": sum(stages)})
    return facts


def embed_images(
    files: list[Path],
    model: torch.nn.Module,
    device: torch.device,
    batch_size: int = 32,
    progress: bool = False,
) -> np.ndarray:
    """Return one vector per image file (float32, n x vector size).

    The vectors are not normalised: the head (package P4) standardises them.
    """
    prepare = preprocess(model)

    def load(path: Path) -> torch.Tensor:
        with Image.open(path) as image:
            return prepare(image.convert("RGB"))

    model = model.to(device)
    chunks = []
    began = time.perf_counter()
    with ThreadPoolExecutor(8) as pool, torch.inference_mode():
        for start in range(0, len(files), batch_size):
            batch = torch.stack(list(pool.map(load, files[start : start + batch_size])))
            chunks.append(model(batch.to(device)).float().cpu())
            done = min(start + batch_size, len(files))
            if progress and (done % (batch_size * 20) == 0 or done == len(files)):
                print_progress(done, len(files), began)
    return torch.cat(chunks).numpy()


def vectors_paths(key: str, source: str) -> tuple[Path, Path]:
    """Files of the saved vectors of one backbone on one registry, and their image list."""
    folder = paths.subdir("embeddings", create=True)
    return folder / f"{key}_{source}.npy", folder / f"{key}_{source}_uids.csv"


def cached_vectors(
    key: str,
    frame: pd.DataFrame,
    source: str,
    device: torch.device | str = "auto",
    progress: bool = False,
) -> np.ndarray:
    """Vectors of every image of a registry, computed once and saved in ``embeddings/``.

    The saved file is reused only if it lists exactly the same images in the
    same order; otherwise the vectors are computed again.
    """
    vectors_path, uids_path = vectors_paths(key, source)
    if vectors_path.is_file() and uids_path.is_file():
        if pd.read_csv(uids_path)["uid"].tolist() == frame["uid"].tolist():
            return np.load(vectors_path)
    if key in EXTERNAL_BACKBONES:
        raise FileNotFoundError(
            f"The vectors of '{key}' are computed outside this environment, and "
            f"{vectors_path.name} is missing or lists other images. From the ml folder run: "
            + EXTERNAL_COMMANDS[key].format(source=source)
        )
    if isinstance(device, str):
        device = devices.select_device(device)
    model = build(key)
    root = paths.data_dir()
    vectors = embed_images([root / f for f in frame["file"]], model, device, progress=progress)
    np.save(vectors_path, vectors)
    frame[["uid"]].to_csv(uids_path, index=False)
    return vectors


# --- Package P4d: more than the class token -----------------------------------
#
# A vision transformer gives one output vector per patch plus the class token.
# The baselines keep only the class token. Package P4d also keeps:
#   - the "summary": class token and mean of the patch tokens side by side
#     (2 x vector size), as in the linear evaluation of DINOv2;
#   - optionally all the tokens, in half precision, for a head that learns
#     which patches to look at (attentive probe). They are large: about 4 GB
#     for 10,015 images with ViT-L/16, so they are written straight to disk.


def tokens_paths(key: str, source: str) -> dict[str, Path]:
    """Files of the token outputs of one backbone on one registry."""
    folder = paths.subdir("embeddings", create=True)
    stem = f"{key}_{source}"
    return {
        "summary": folder / f"{stem}_clsmean.npy",
        "tokens": folder / f"{stem}_tokens.npy",
        "uids": folder / f"{stem}_tokens_uids.csv",
    }


def embed_tokens(
    files: list[Path],
    model: torch.nn.Module,
    device: torch.device,
    tokens_file: Path | None = None,
    batch_size: int = 32,
    progress: bool = False,
) -> np.ndarray:
    """Class token + mean of the patch tokens for every image (float32, n x 2 vector size).

    With ``tokens_file`` every token of every image is also written there, in
    float16, as an array of shape (images, tokens, vector size).
    """
    if not hasattr(model, "num_prefix_tokens"):
        raise ValueError("Only vision transformers have patch tokens.")
    prepare = preprocess(model)
    prefix = model.num_prefix_tokens  # class token (and register tokens, if any)

    def load(path: Path) -> torch.Tensor:
        with Image.open(path) as image:
            return prepare(image.convert("RGB"))

    model = model.to(device)
    store = None
    summaries = []
    began = time.perf_counter()
    with ThreadPoolExecutor(8) as pool, torch.inference_mode():
        for start in range(0, len(files), batch_size):
            batch = torch.stack(list(pool.map(load, files[start : start + batch_size])))
            tokens = model.forward_features(batch.to(device)).float()  # after the final norm
            cls, patches = tokens[:, 0], tokens[:, prefix:]
            summaries.append(torch.cat([cls, patches.mean(dim=1)], dim=1).cpu())
            if tokens_file is not None:
                if store is None:
                    shape = (len(files), tokens.shape[1], tokens.shape[2])
                    store = np.lib.format.open_memmap(
                        tokens_file, mode="w+", dtype=np.float16, shape=shape
                    )
                store[start : start + len(batch)] = tokens.half().cpu().numpy()
            done = min(start + batch_size, len(files))
            if progress and (done % (batch_size * 20) == 0 or done == len(files)):
                print_progress(done, len(files), began)
    if store is not None:
        store.flush()
    return torch.cat(summaries).numpy()


def cached_tokens(
    key: str,
    frame: pd.DataFrame,
    source: str,
    device: torch.device | str = "auto",
    keep_tokens: bool = False,
    progress: bool = False,
) -> np.ndarray:
    """Class token + patch mean of every image of a registry, computed once and saved.

    Reused only if the saved image list is identical (and, with
    ``keep_tokens``, if the token file exists too).
    """
    files = tokens_paths(key, source)
    ready = files["summary"].is_file() and files["uids"].is_file()
    if ready and keep_tokens:
        ready = files["tokens"].is_file()
    if ready and pd.read_csv(files["uids"])["uid"].tolist() == frame["uid"].tolist():
        return np.load(files["summary"])
    if isinstance(device, str):
        device = devices.select_device(device)
    model = build(key)
    root = paths.data_dir()
    summary = embed_tokens(
        [root / f for f in frame["file"]],
        model,
        device,
        tokens_file=files["tokens"] if keep_tokens else None,
        progress=progress,
    )
    np.save(files["summary"], summary)
    frame[["uid"]].to_csv(files["uids"], index=False)
    return summary


def load_tokens(key: str, source: str) -> np.ndarray:
    """All saved tokens, opened from disk without reading them into memory."""
    return np.load(tokens_paths(key, source)["tokens"], mmap_mode="r")
