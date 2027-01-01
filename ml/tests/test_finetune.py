"""Tests for the fine-tuning recipes (package M3-P1). A tiny vision transformer with
random weights stands in for PanDerm: nothing is downloaded."""

import copy

import numpy as np
import pandas as pd
import pytest
import timm
import torch
from PIL import Image

from neo import finetune
from neo.probes import LogitAdjustedLogistic

CLASSES = ["mel", "nv", "vasc"]


def tiny_vit():
    torch.manual_seed(0)
    return timm.create_model(
        "vit_tiny_patch16_224", pretrained=False, num_classes=0, depth=6, embed_dim=48, num_heads=3
    ).eval()


def vectors_of(backbone, images):
    with torch.inference_mode():
        tokens = backbone.forward_features(images)
    return torch.cat([tokens[:, 0], tokens[:, 1:].mean(dim=1)], dim=1).numpy()


@pytest.fixture
def images():
    torch.manual_seed(1)
    return torch.rand(30, 3, 224, 224)


@pytest.fixture
def diagnosis():
    return np.array(["nv"] * 18 + ["mel"] * 8 + ["vasc"] * 4)


def started_model(recipe, images, diagnosis):
    backbone = tiny_vit()
    logistic = LogitAdjustedLogistic(C=0.1).fit(vectors_of(backbone, images), diagnosis)
    expected = logistic.predict_proba(vectors_of(backbone, images))
    finetune.apply_recipe(backbone, recipe)
    model = finetune.FineTunedClassifier(backbone, CLASSES)
    model.start_from(logistic)
    return model, expected


@pytest.mark.parametrize("recipe", finetune.RECIPES)
def test_before_training_the_model_equals_the_frozen_baseline(recipe, images, diagnosis):
    model, expected = started_model(recipe, images, diagnosis)
    with torch.inference_mode():
        found = model.eval().probabilities(images).numpy()
    np.testing.assert_allclose(found, expected, atol=1e-4)


@pytest.mark.parametrize("recipe", finetune.RECIPES)
def test_a_training_step_changes_only_the_chosen_weights(recipe, images, diagnosis):
    model, _ = started_model(recipe, images, diagnosis)
    before = copy.deepcopy(dict(model.named_parameters()))
    settings = finetune.Settings(recipe=recipe, learning_rate=1e-2)
    optimiser, schedule = finetune.make_optimiser(model, settings, steps=4)
    targets = torch.as_tensor([CLASSES.index(d) for d in diagnosis])
    for _ in range(3):
        finetune.train_step(model, optimiser, schedule, images, targets)
    changed = {n for n, p in model.named_parameters() if not torch.equal(p, before[n])}
    allowed = {n for n, p in model.named_parameters() if p.requires_grad}
    assert changed == allowed
    body = {n for n in changed if n.startswith("backbone.")}
    if recipe == "lora":
        assert body and all(".qkv.up." in n or ".qkv.down." in n for n in body)
    else:
        blocks = {n.split(".")[2] for n in body if n.startswith("backbone.blocks.")}
        assert blocks == {"2", "3", "4", "5"}  # the last 4 of 6


def test_unknown_recipe_is_rejected():
    with pytest.raises(ValueError):
        finetune.apply_recipe(tiny_vit(), "everything")


def test_inner_split_keeps_lesions_apart_and_refuses_other_parts():
    frame = pd.DataFrame(
        {
            "split": "train",
            "lesion_id": [f"L{i // 2}" for i in range(200)],
            "diagnosis": ["nv" if (i // 2) % 4 else "mel" for i in range(200)],
        }
    )
    fitted, held = finetune.inner_split(frame)
    lesions = frame["lesion_id"].to_numpy()
    assert not set(lesions[fitted]) & set(lesions[held])
    assert len(fitted) + len(held) == 200
    assert 30 <= len(held) <= 50
    frame.loc[0, "split"] = "val"
    with pytest.raises(ValueError):
        finetune.inner_split(frame)


def test_image_batches_keep_the_order(tmp_path):
    files = []
    for value in range(7):
        files.append(tmp_path / f"{value}.png")
        Image.new("RGB", (4, 4), (value, value, value)).save(files[-1])
    seen = finetune.image_batches(files, lambda im: torch.tensor(im.getpixel((0, 0))[0]), 3)
    batches = [b.tolist() for b in seen]
    assert batches == [[0, 1, 2], [3, 4, 5], [6]]


def test_fit_records_the_starting_point_and_every_epoch(tmp_path, images, diagnosis):
    model, _ = started_model("lora", images, diagnosis)
    files = []
    for i in range(len(diagnosis)):
        files.append(tmp_path / f"{i}.jpg")
        Image.fromarray((images[i].permute(1, 2, 0).numpy() * 255).astype("uint8")).save(files[-1])
    settings = finetune.Settings(recipe="lora", epochs=2, batch_size=8)
    history = finetune.fit(
        model, settings, files, diagnosis, torch.device("cpu"), held_out=(files, diagnosis)
    )
    assert [row["epoch"] for row in history] == [0, 1, 2]
    assert all(np.isfinite(row["balanced_log_loss"]) for row in history)


def test_stopping_early_keeps_the_planned_decay(tmp_path, images, diagnosis, monkeypatch):
    planned = []
    original = finetune.make_optimiser

    def spy(model, settings, steps):
        planned.append(steps)
        return original(model, settings, steps)

    monkeypatch.setattr(finetune, "make_optimiser", spy)
    files = []
    for i in range(len(diagnosis)):
        files.append(tmp_path / f"{i}.png")
        Image.new("RGB", (32, 32), (i, i, i)).save(files[-1])
    model, _ = started_model("lora", images, diagnosis)
    settings = finetune.Settings(recipe="lora", epochs=10, batch_size=10)
    cpu = torch.device("cpu")
    history = finetune.fit(model, settings, files, diagnosis, cpu, stop_after=1)
    assert planned == [30]  # 3 steps for each of the 10 planned epochs
    assert [row["epoch"] for row in history] == [1]
    with pytest.raises(ValueError):
        finetune.fit(model, settings, files, diagnosis, cpu, stop_after=11)
