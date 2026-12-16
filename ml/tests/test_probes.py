"""Tests for the heads of package P4d and the paired comparison. Small invented
data only: nothing is downloaded and the real images are never read."""

import numpy as np
import pandas as pd
import pytest

from neo import head_study, metrics, probes
from tests.test_baseline import CLASSES, fake_frame, separable_vectors

# On 210 invented vectors the real MLP settings make only a few updates; these learn quickly.
QUICK = {"mlp": {"hidden": 64, "epochs": 100, "learning_rate": 1e-3}}


@pytest.mark.parametrize("name", sorted(probes.PROBES))
def test_every_head_gives_probabilities_and_learns(name):
    vectors, diagnosis, _ = separable_vectors(per_class=30)
    probe = probes.PROBES[name]
    settings = QUICK.get(name, probe.settings()[0])
    model = probe.build(**settings).fit(vectors, diagnosis)
    probabilities = model.predict_proba(vectors)
    assert list(model.classes_) == CLASSES
    assert probabilities.shape == (len(diagnosis), 7)
    assert np.allclose(probabilities.sum(axis=1), 1.0)
    assert (probabilities >= 0).all()
    predicted = np.asarray(model.classes_)[probabilities.argmax(axis=1)]
    assert (predicted == diagnosis).mean() > 0.9  # well-separated classes: every head finds them
    assert probes.learned_numbers(model) >= 0


def test_every_head_respects_the_same_budget():
    for probe in probes.PROBES.values():
        assert 1 <= len(probe.settings()) <= probes.MAX_SETTINGS


def test_balanced_log_loss_on_a_known_example():
    classes = ["a", "b"]
    diagnosis = np.array(["a", "a", "a", "b"])
    probabilities = np.array([[0.5, 0.5], [0.5, 0.5], [0.5, 0.5], [0.25, 0.75]])
    # Class a: -log 0.5; class b: -log 0.75; each class counts once, whatever its size.
    expected = (-np.log(0.5) - np.log(0.75)) / 2
    assert probes.balanced_log_loss(diagnosis, probabilities, classes) == pytest.approx(expected)


def test_knn_with_one_neighbour_returns_the_class_of_the_closest_image():
    vectors, diagnosis, _ = separable_vectors(per_class=10)
    model = probes.CosineKNN(k=1, temperature=0.07).fit(vectors, diagnosis)
    predicted = model.classes_[model.predict_proba(vectors).argmax(axis=1)]
    assert (predicted == diagnosis).all()  # each image is its own nearest neighbour


def test_logit_adjustment_favours_the_rare_classes():
    vectors, diagnosis, _ = separable_vectors(per_class=40, seed=1)
    keep = (diagnosis != "df") | (np.arange(len(diagnosis)) % 8 == 0)  # make df rare
    vectors, diagnosis = vectors[keep], diagnosis[keep]
    plain = probes.LogitAdjustedLogistic(C=0.01, tau=0.0).fit(vectors, diagnosis)
    adjusted = probes.LogitAdjustedLogistic(C=0.01, tau=1.0).fit(vectors, diagnosis)
    column = list(plain.classes_).index("df")
    assert (
        adjusted.predict_proba(vectors)[:, column] > plain.predict_proba(vectors)[:, column]
    ).all()


def test_mlp_is_reproducible_with_the_same_seed():
    vectors, diagnosis, _ = separable_vectors(per_class=20)
    first = probes.MLPHead(hidden=32, epochs=5).fit(vectors, diagnosis).predict_proba(vectors)
    second = probes.MLPHead(hidden=32, epochs=5).fit(vectors, diagnosis).predict_proba(vectors)
    assert np.array_equal(first, second)


def test_tuning_keeps_the_setting_with_the_lowest_loss():
    vectors, diagnosis, lesions = separable_vectors(per_class=30)
    tuned = probes.tune("knn", vectors, diagnosis, lesions, folds=3)
    assert len(tuned.search) == len(probes.PROBES["knn"].settings())
    best = tuned.search.loc[tuned.search["balanced_log_loss"].idxmin()]
    assert tuned.best == {"k": int(best["k"]), "temperature": float(best["temperature"])}
    assert tuned.classes == CLASSES and tuned.fit_seconds >= 0


def test_paired_difference_of_a_model_with_itself_is_zero():
    rng = np.random.default_rng(0)
    diagnosis = np.array(CLASSES * 10)
    probabilities = rng.dirichlet(np.ones(7), len(diagnosis))
    lesions = np.arange(len(diagnosis))
    result = metrics.paired_difference(
        diagnosis, probabilities, probabilities, CLASSES, lesions, rounds=50
    )
    for value in result.values():
        assert value["difference"] == 0 and value["low"] == 0 and value["high"] == 0
        assert value["share_a_better"] == 0  # never strictly ahead of itself


def test_paired_difference_finds_a_better_model():
    rng = np.random.default_rng(0)
    diagnosis = np.array(CLASSES * 20)
    perfect = np.tile(np.eye(7), (20, 1))
    noise = rng.dirichlet(np.ones(7), len(diagnosis))
    lesions = np.arange(len(diagnosis))
    result = metrics.paired_difference(diagnosis, perfect, noise, CLASSES, lesions, rounds=100)
    assert result["balanced_accuracy"]["difference"] > 0.5
    assert (
        result["balanced_accuracy"]["low"] > 0
        and result["balanced_accuracy"]["share_a_better"] == 1
    )


def test_head_study_never_uses_the_test_part():
    frame, vectors = fake_frame()
    vectors[(frame["split"] == "test").to_numpy()] = np.nan  # any use of a test row would fail
    outcome = head_study.run_one("resnet50_in1k", "knn", vectors, frame, rounds=20)
    validation = frame[frame["split"] == "val"]
    assert outcome["results"]["all"]["images"] == len(validation)
    assert outcome["predictions"]["uid"].tolist() == validation["uid"].tolist()
    row = head_study.settings_row(outcome)
    assert row["settings_tried"] == len(probes.PROBES["knn"].settings())


def test_paired_comparisons_cover_heads_and_backbones():
    pairs = head_study.pairs_to_compare(["dinov2_vitl14", "panderm_large"], ["logistic", "mlp"])
    assert (("dinov2_vitl14", "mlp"), ("dinov2_vitl14", "logistic")) in pairs
    assert (("panderm_large", "logistic"), ("dinov2_vitl14", "logistic")) in pairs
    assert all(a != b for a, b in pairs)


def test_saved_predictions_are_compared_on_the_same_images(monkeypatch, tmp_path):
    monkeypatch.setenv("NEO_DATA_DIR", str(tmp_path))
    frame, vectors = fake_frame()
    for head in ("logistic", "knn"):
        outcome = head_study.run_one("resnet50_in1k", head, vectors, frame, rounds=10)
        outcome["predictions"].to_csv(
            head_study.predictions_file("fake", "resnet50_in1k", head), index=False
        )
    pairs = [(("resnet50_in1k", "knn"), ("resnet50_in1k", "logistic"))]
    rows = pd.DataFrame(head_study.paired_rows(frame, "fake", 20, pairs))
    assert set(rows["subgroup"]) == set(head_study.PAIRED_SUBGROUPS)
    assert {"difference", "low", "high", "share_a_better"} <= set(rows.columns)


def test_level_two_is_compared_with_level_one_and_across_backbones():
    keys = ["dinov2_vitl14", "dinov2_vitl14+clsmean", "panderm_large", "panderm_large+clsmean"]
    pairs = head_study.pairs_to_compare(keys, ["logistic", "mlp"])
    assert (("panderm_large+clsmean", "mlp"), ("panderm_large", "mlp")) in pairs
    assert (("panderm_large+clsmean", "mlp"), ("dinov2_vitl14+clsmean", "mlp")) in pairs
    # a backbone is never compared with another one reading different features
    assert (("panderm_large", "mlp"), ("dinov2_vitl14+clsmean", "mlp")) not in pairs
    assert (("panderm_large+clsmean", "mlp"), ("dinov2_vitl14", "mlp")) not in pairs


def test_tuning_reports_its_progress():
    vectors, diagnosis, lesions = separable_vectors(per_class=20)
    seen = []
    probes.tune(
        "prototypes", vectors, diagnosis, lesions, folds=3, progress=lambda *a: seen.append(a)
    )
    total = len(probes.PROBES["prototypes"].settings())
    assert seen == [(n, total) for n in range(1, total + 1)]
