"""Tests for the final models of package M3-P1 and for the selection rule."""

import numpy as np
import pandas as pd
import pytest
import timm
import torch

from neo import final_models, finetune
from neo.baseline import RESULTS_DIR

TUNED = "panderm_large_lora_lr0.0003_seed2026"
CLASSES = ["mel", "nv", "vasc"]


def paired_table(**changes):
    """Differences in which the fine-tuned model wins everywhere, with some values changed."""
    values = {
        "attentive_isic": 0.50,
        "validation_ahead": 0.99,
        "isic2018_ahead": 0.99,
        "validation_auc": 0.0,
        "isic2018_auc": 0.0,
        **changes,
    }
    rows = []

    def add(a, b, which, metric, difference, share):
        rows.append(
            dict(a=a, b=b, set=which, metric=metric, difference=difference, share_a_better=share)
        )

    reference, attentive = final_models.REFERENCE, final_models.ATTENTIVE
    add(attentive, reference, "isic2018", "balanced_accuracy", 0.0, values["attentive_isic"])
    for frozen in (reference, attentive):
        for which in final_models.SETS:
            add(TUNED, frozen, which, "balanced_accuracy", 0.02, values[f"{which}_ahead"])
            add(TUNED, frozen, which, "malignant_auc", values[f"{which}_auc"], 0.5)
    return pd.DataFrame(rows)


def test_the_fine_tuned_model_wins_only_when_every_check_passes():
    assert final_models.decide(paired_table(), TUNED)["chosen"] == TUNED
    for change in (
        {"validation_ahead": 0.94},
        {"isic2018_ahead": 0.94},
        {"validation_auc": -0.011},
        {"isic2018_auc": -0.011},
    ):
        verdict = final_models.decide(paired_table(**change), TUNED)
        assert verdict["chosen"] == final_models.REFERENCE, change


def test_the_attentive_head_replaces_the_reference_only_from_95_percent():
    below = final_models.decide(paired_table(attentive_isic=0.949), TUNED)
    above = final_models.decide(paired_table(attentive_isic=0.95), TUNED)
    assert below["frozen"] == final_models.REFERENCE
    assert above["frozen"] == final_models.ATTENTIVE


def test_a_missing_comparison_stops_the_decision():
    with pytest.raises(ValueError):
        final_models.decide(paired_table().iloc[1:], TUNED)


@pytest.mark.parametrize("recipe", finetune.RECIPES)
def test_the_settings_are_the_best_of_the_search(recipe):
    table = pd.read_csv(RESULTS_DIR / f"finetune_search_ham10000_panderm_large_{recipe}.csv")
    best = table[table["epoch"] > 0].sort_values("balanced_log_loss").iloc[0]
    assert final_models.CHOSEN[recipe] == (best["learning_rate"], best["epoch"])


@pytest.mark.parametrize("recipe", finetune.RECIPES)
def test_saved_weights_give_back_the_same_model(recipe, tmp_path):
    def backbone():
        torch.manual_seed(0)
        return timm.create_model(
            "vit_tiny_patch16_224",
            pretrained=False,
            num_classes=0,
            depth=6,
            embed_dim=48,
            num_heads=3,
        ).eval()

    body = backbone()
    finetune.apply_recipe(body, recipe)
    model = finetune.FineTunedClassifier(body, CLASSES)
    with torch.no_grad():
        for parameter in model.parameters():
            if parameter.requires_grad:
                parameter.add_(0.01 * torch.randn_like(parameter))
        model.mean.fill_(0.1)
        model.log_prior.copy_(torch.tensor([-1.0, -0.5, -3.0]))
    file = tmp_path / "model.pt"
    final_models.save_weights(model, finetune.Settings(recipe=recipe), file)
    again, settings = final_models.load_weights(file, backbone())
    images = torch.rand(2, 3, 224, 224)
    with torch.inference_mode():
        torch.testing.assert_close(model.eval().probabilities(images), again.probabilities(images))
    assert settings.recipe == recipe and again.classes == CLASSES


def test_predictions_of_other_images_are_refused(tmp_path, monkeypatch):
    monkeypatch.setenv("NEO_DATA_DIR", str(tmp_path))
    frame = pd.DataFrame({"uid": ["a", "b"]})
    values = np.array([[0.2, 0.3, 0.5], [0.1, 0.8, 0.1]])
    final_models.save_predictions("m", "validation", frame, values, CLASSES)
    found, classes = final_models.read_predictions("m", "validation", frame)
    np.testing.assert_allclose(found, values)
    assert classes == CLASSES
    with pytest.raises(ValueError):
        final_models.read_predictions("m", "validation", frame.iloc[::-1])


def test_dinov2_gets_the_recipe_with_the_best_validation_accuracy(tmp_path, monkeypatch):
    monkeypatch.setenv("NEO_DATA_DIR", str(tmp_path))
    frame = pd.DataFrame({"uid": list("abc"), "diagnosis": CLASSES})
    for recipe, values in (("last_blocks", np.eye(3)[[0, 1, 1]]), ("lora", np.eye(3))):
        name = final_models.final_settings("panderm_large", recipe, 2026).name
        final_models.save_predictions(name, "validation", frame, values, CLASSES)
    assert final_models.best_recipe("panderm_large", frame) == "lora"
