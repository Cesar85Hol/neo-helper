"""Tests for the frozen backbones. The architecture tests use random weights
(nothing is downloaded); the last test uses the real weights when they are on
disk and is skipped otherwise."""

import numpy as np
import pandas as pd
import pytest
import torch
from PIL import Image

from neo import backbones
from neo.data.sources import SOURCES

# Size of the vector each backbone produces, and its parameters without the
# classifier (from the model cards: 25.6M, 86.6M and 304.4M with the classifier).
# PanDerm: 303,326,208 in the checkpoint encoder plus 24 x 1024 zero key biases
# that timm keeps and PanDerm does not.
EXPECTED = {
    "resnet50_in1k": {"vector_size": 2048, "parameters": (23.4e6, 23.6e6)},
    "vit_base_in21k": {"vector_size": 768, "parameters": (85.7e6, 85.9e6)},
    "dinov2_vitl14": {"vector_size": 1024, "parameters": (303e6, 305e6)},
    "panderm_large": {"vector_size": 1024, "parameters": (303.35e6, 303.36e6)},
}


@pytest.fixture(scope="module")
def random_models():
    """Each backbone with random weights, built once for all tests."""
    return {key: backbones.build(key, pretrained=False) for key in backbones.BACKBONES}


def test_every_backbone_has_verified_weights_in_the_catalogue():
    for key in backbones.BACKBONES:
        source = SOURCES[key]
        weights_name = backbones.get_backbone(key).weights_name
        assert source.folder == "weights"
        weights = next(f for f in source.files if f.name == weights_name)
        assert weights.checksum.startswith("sha256:")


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


def fake_registry(folder, count=5):
    """A tiny registry with real JPEG files in a temporary data folder."""
    images = folder / "raw" / "fake" / "images"
    images.mkdir(parents=True)
    rng = np.random.default_rng(0)
    rows = []
    for number in range(count):
        name = f"img{number}.jpg"
        pixels = rng.integers(0, 255, (60, 80, 3), dtype=np.uint8)
        Image.fromarray(pixels).save(images / name)
        rows.append({"uid": f"fake/{number}", "file": f"raw/fake/images/{name}"})
    return pd.DataFrame(rows)


def test_one_vector_per_image_in_order(random_models, tmp_path):
    frame = fake_registry(tmp_path)
    model = random_models["resnet50_in1k"]
    files = [tmp_path / f for f in frame["file"]]
    together = backbones.embed_images(files, model, torch.device("cpu"), batch_size=2)
    alone = backbones.embed_images(files[3:4], model, torch.device("cpu"))
    assert together.shape == (5, 2048) and together.dtype == np.float32
    np.testing.assert_allclose(together[3], alone[0], rtol=1e-4, atol=1e-5)  # batches keep order


def test_vectors_are_saved_and_reused(monkeypatch, tmp_path, random_models):
    monkeypatch.setenv("NEO_DATA_DIR", str(tmp_path))
    frame = fake_registry(tmp_path, count=3)
    calls = []

    def fake_build(key, pretrained=True):
        calls.append(key)
        return random_models[key]

    monkeypatch.setattr(backbones, "build", fake_build)
    first = backbones.cached_vectors("resnet50_in1k", frame, "fake", "cpu")
    second = backbones.cached_vectors("resnet50_in1k", frame, "fake", "cpu")
    assert calls == ["resnet50_in1k"]  # the second time the vectors come from disk
    np.testing.assert_array_equal(first, second)
    backbones.cached_vectors("resnet50_in1k", frame.iloc[:2], "fake", "cpu")
    assert len(calls) == 2  # a different image list means new vectors


def test_class_token_of_the_summary_is_the_baseline_vector(random_models, tmp_path):
    frame = fake_registry(tmp_path, count=3)
    model = random_models["vit_base_in21k"]
    files = [tmp_path / f for f in frame["file"]]
    tokens_file = tmp_path / "tokens.npy"
    summary = backbones.embed_tokens(files, model, torch.device("cpu"), tokens_file, batch_size=2)
    vectors = backbones.embed_images(files, model, torch.device("cpu"))
    assert summary.shape == (3, 2 * 768)
    np.testing.assert_allclose(summary[:, :768], vectors, rtol=1e-4, atol=1e-5)
    tokens = np.load(tokens_file, mmap_mode="r")
    assert tokens.shape == (3, 197, 768) and tokens.dtype == np.float16  # class token + 196 patches
    patch_mean = tokens[:, 1:].astype(np.float32).mean(axis=1)
    np.testing.assert_allclose(summary[:, 768:], patch_mean, atol=2e-2)  # float16 rounding


def test_tokens_are_saved_and_reused(monkeypatch, tmp_path, random_models):
    monkeypatch.setenv("NEO_DATA_DIR", str(tmp_path))
    frame = fake_registry(tmp_path, count=2)
    calls = []

    def fake_build(key, pretrained=True):
        calls.append(key)
        return random_models[key]

    monkeypatch.setattr(backbones, "build", fake_build)
    backbones.cached_tokens("vit_base_in21k", frame, "fake", "cpu")
    backbones.cached_tokens("vit_base_in21k", frame, "fake", "cpu")
    assert calls == ["vit_base_in21k"]
    backbones.cached_tokens("vit_base_in21k", frame, "fake", "cpu", keep_tokens=True)
    assert len(calls) == 2  # the token file was missing: computed again
    assert backbones.load_tokens("vit_base_in21k", "fake").shape == (2, 197, 768)


def test_resnet_has_no_patch_tokens(random_models, tmp_path):
    frame = fake_registry(tmp_path, count=1)
    with pytest.raises(ValueError, match="vision transformers"):
        backbones.embed_tokens(
            [tmp_path / f for f in frame["file"]],
            random_models["resnet50_in1k"],
            torch.device("cpu"),
        )


def test_external_backbone_explains_how_to_get_its_vectors(monkeypatch, tmp_path):
    monkeypatch.setenv("NEO_DATA_DIR", str(tmp_path))
    frame = pd.DataFrame({"uid": ["a", "b"], "file": ["a.jpg", "b.jpg"]})
    assert "derm_foundation" in backbones.all_keys()
    with pytest.raises(FileNotFoundError, match="embed_derm_foundation.py"):
        backbones.cached_vectors("derm_foundation", frame, "fake")
    with pytest.raises(ValueError, match="TensorFlow"):
        backbones.build("derm_foundation")


def test_external_vectors_are_read_like_the_others(monkeypatch, tmp_path):
    monkeypatch.setenv("NEO_DATA_DIR", str(tmp_path))
    frame = pd.DataFrame({"uid": ["a", "b"], "file": ["a.jpg", "b.jpg"]})
    vectors_path, uids_path = backbones.vectors_paths("derm_foundation", "fake")
    np.save(vectors_path, np.ones((2, 6144), dtype=np.float32))
    frame[["uid"]].to_csv(uids_path, index=False)
    assert backbones.cached_vectors("derm_foundation", frame, "fake").shape == (2, 6144)


def test_derm_foundation_input_is_the_centred_square(tmp_path):
    """The TensorFlow script cuts the centred square, as the other backbones do."""
    import importlib.util
    import io
    from pathlib import Path

    script = Path(__file__).resolve().parents[1] / "tf" / "embed_derm_foundation.py"
    spec = importlib.util.spec_from_file_location("embed_derm_foundation", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)  # TensorFlow is imported only inside main()
    image = np.zeros((450, 600, 3), dtype=np.uint8)
    image[:, 75:525] = 255  # white exactly where the centred square is
    Image.fromarray(image).save(tmp_path / "wide.jpg", quality=100)
    with Image.open(io.BytesIO(module.centred_square_png(tmp_path / "wide.jpg"))) as square:
        assert square.size == (450, 450)
        assert np.asarray(square).mean() > 250  # only the white part is kept
