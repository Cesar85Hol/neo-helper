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

from dataclasses import dataclass
from pathlib import Path

import timm
import torch
from torchvision import transforms

from neo import paths
from neo.data.sources import SOURCES

INPUT_SIZE = 224


@dataclass(frozen=True)
class Backbone:
    """One frozen backbone and where its weights come from."""

    key: str  # same key as the catalogue entry of its weights
    timm_name: str
    family: str  # "cnn" (convolutional network) or "vit" (vision transformer)
    pretraining: str  # what the model learned from
    patch: int | None = None  # side of an image patch in pixels (vision transformers only)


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
    )
}


def get_backbone(key: str) -> Backbone:
    if key not in BACKBONES:
        raise ValueError(f"Unknown backbone '{key}'. Available: {sorted(BACKBONES)}")
    return BACKBONES[key]


def weights_file(key: str) -> Path:
    """Where ``neo-data download <key> --yes`` puts the weights."""
    source = SOURCES[key]
    return paths.subdir(source.folder) / key / "model.safetensors"


def build(key: str, pretrained: bool = True) -> torch.nn.Module:
    """Create the backbone without its classification layer, in evaluation mode.

    With ``pretrained=False`` the weights are random: useful only for tests
    and to describe the architecture without downloading anything.
    """
    backbone = get_backbone(key)
    options: dict = {"num_classes": 0}  # no classifier: the model returns a vector
    if backbone.family == "vit":
        # Vision transformers are built for 224 pixels; timm adapts the
        # position embeddings when the weights were trained at another size.
        options["img_size"] = INPUT_SIZE
    if pretrained:
        file = weights_file(key)
        if not file.is_file():
            raise FileNotFoundError(
                f"Weights of '{key}' not found in {file.parent}. "
                f"Get them with: neo-data download {key} --yes"
            )
        options["pretrained_cfg_overlay"] = {"file": str(file)}
    model = timm.create_model(backbone.timm_name, pretrained=pretrained, **options)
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
