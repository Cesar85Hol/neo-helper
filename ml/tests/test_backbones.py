"""Tests for the frozen backbones. The architecture tests use random weights
(nothing is downloaded); the last test uses the real weights when they are on
disk and is skipped otherwise."""

import numpy as np
import pytest
import torch
from PIL import Image

from neo import backbones
from neo.data.sources import SOURCES

# Size of the vector each backbone produces, and its parameters without the
# classifier (from the model cards: 25.6M, 86.6M and 304.4M with the classifier).
EXPECTED = {
    "resnet50_in1k": {"vector_size": 2048, "parameters": (23.4e6, 23.6e6)},
    "vit_base_in21k": {"vector_size": 768, "parameters": (85.7e6, 85.9e6)},
    "dinov2_vitl14": {"vector_size": 1024, "parameters": (303e6, 305e6)},
}


@pytest.fixture(scope="module")
def random_models():
    """Each backbone with random weights, built once for all tests."""
    return {key: backbones.build(key, pretrained=False) for key in backbones.BACKBONES}


def test_every_backbone_has_verified_weights_in_the_catalogue():
    for key in backbones.BACKBONES:
        source = SOURCES[key]
        assert source.folder == "weights"
        assert any(f.name == "model.safetensors" for f in source.files)


def test_unknown_backbone_is_rejected():
    with pytest.raises(ValueError):
        backbones.get_backbone("alexnet")


@pytest.mark.parametrize("key", sorted(backbones.BACKBONES))
def test_vector_size_and_parameters(key, random_models):
    model = random_models[key]
    with torch.inference_mode():
        vectors = model(torch.rand(2, 3, 224, 224))
    facts = backbones.describe(key, model)
    assert vectors.shape == (2, EXPECTED[key]["vector_size"])
    assert facts["vector_size"] == EXPECTED[key]["vector_size"]
    low, high = EXPECTED[key]["parameters"]
    assert low < facts["parameters"] < high


def test_vision_transformers_cut_the_image_into_patches(random_models):
    vit = backbones.describe("vit_base_in21k", random_models["vit_base_in21k"])
    dino = backbones.describe("dinov2_vitl14", random_models["dinov2_vitl14"])
    assert (vit["patches"], vit["blocks"]) == (196, 12)  # 224 / 16 = 14 per side
    assert (dino["patches"], dino["blocks"]) == (256, 24)  # 224 / 14 = 16 per side


def test_resnet_has_four_stages(random_models):
    facts = backbones.describe("resnet50_in1k", random_models["resnet50_in1k"])
    assert facts["stages"] == [3, 4, 6, 3]


def test_backbones_are_frozen(random_models):
    for model in random_models.values():
        assert not any(p.requires_grad for p in model.parameters())
        assert not model.training


def test_preprocessing_gives_a_224_square(random_models):
    image = Image.fromarray(np.full((450, 600, 3), 128, dtype=np.uint8))  # HAM10000 size
    for model in random_models.values():
        tensor = backbones.preprocess(model)(image)
        assert tensor.shape == (3, 224, 224)


def test_missing_weights_give_a_clear_message(monkeypatch, tmp_path):
    monkeypatch.setenv("NEO_DATA_DIR", str(tmp_path))
    with pytest.raises(FileNotFoundError, match="neo-data download resnet50_in1k"):
        backbones.build("resnet50_in1k")


@pytest.mark.parametrize("key", sorted(backbones.BACKBONES))
def test_real_weights_are_loaded(key, random_models):
    if not backbones.weights_file(key).is_file():
        pytest.skip(f"weights of {key} not downloaded")
    trained = backbones.build(key)
    first = next(iter(trained.state_dict().values()))
    random = next(iter(random_models[key].state_dict().values()))
    assert not torch.equal(first, random)  # the file really replaced the random weights
