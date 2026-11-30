"""Tests for the metrics, the linear head and the baseline run. Small invented
data only: nothing is downloaded and the real images are never read."""

import numpy as np
import pandas as pd
import pytest

from neo import baseline, heads, metrics

CLASSES = ["akiec", "bcc", "bkl", "df", "mel", "nv", "vasc"]


# --- metrics -----------------------------------------------------------------


def test_malignancy_score_sums_the_malignant_classes():
    probabilities = np.array([[0.1, 0.2, 0.0, 0.0, 0.3, 0.4, 0.0]])
    assert metrics.malignancy_score(probabilities, CLASSES)[0] == pytest.approx(0.6)


def test_specificity_at_sensitivity_on_a_known_example():
    malignant = np.array([1, 1, 1, 1, 0, 0, 0, 0])
    score = np.array([0.9, 0.8, 0.7, 0.2, 0.6, 0.3, 0.1, 0.05])
    # To find all 4 tumours the threshold must go down to 0.2: 2 of 4 benign stay below it.
    assert metrics.specificity_at_sensitivity(malignant, score, 0.95) == pytest.approx(0.5)
    # 3 of 4 tumours (75%) are found above 0.7, where no benign lesion is.
    assert metrics.specificity_at_sensitivity(malignant, score, 0.75) == pytest.approx(1.0)


def test_partial_auc_limits():
    malignant = np.array([1] * 50 + [0] * 50)
    perfect = np.r_[np.ones(50), np.zeros(50)]
    assert metrics.partial_auc(malignant, perfect) == pytest.approx(0.2)
    noise = np.random.default_rng(0).random(100_000)
    big = np.r_[np.ones(50_000), np.zeros(50_000)]
    assert metrics.partial_auc(big, noise) == pytest.approx(0.02, abs=0.002)  # random model


def test_point_metrics_of_a_perfect_model():
    diagnosis = np.array(CLASSES * 3)
    probabilities = np.tile(np.eye(7), (3, 1))
    result = metrics.point_metrics(diagnosis, probabilities, CLASSES)
    assert result["balanced_accuracy"] == 1.0
    assert result["malignant_auc"] == 1.0 and result["specificity_at_sensitivity_95"] == 1.0
    assert all(result[f"auc_{name}"] == 1.0 for name in CLASSES)


def test_bootstrap_draws_whole_lesions_and_is_reproducible():
    lesions = np.array(["a", "a", "b", "c", "c", "c"])
    seen = []

    def record(rows):
        seen.append(rows)
        return {"size": float(len(rows))}

    first = metrics.bootstrap(record, lesions, rounds=50, seed=1)
    for rows in seen:  # a lesion is always drawn with all its images
        drawn = lesions[rows]
        for lesion in set(drawn):
            assert (drawn == lesion).sum() % (lesions == lesion).sum() == 0
    assert metrics.bootstrap(record, lesions, rounds=50, seed=1) == first


def test_interval_contains_the_value():
    rng = np.random.default_rng(0)
    diagnosis = rng.choice(CLASSES, 400)
    probabilities = rng.dirichlet(np.ones(7), 400)
    probabilities[np.arange(400), [CLASSES.index(d) for d in diagnosis]] += 0.5
    probabilities /= probabilities.sum(axis=1, keepdims=True)
    result = metrics.evaluate(diagnosis, probabilities, CLASSES, np.arange(400), rounds=200)
    for value in result.values():
        assert value["low"] <= value["value"] <= value["high"]


# --- linear head -------------------------------------------------------------


def separable_vectors(per_class=30, size=16, seed=0):
    """Vectors where each class has its own centre: a linear head must find them."""
    rng = np.random.default_rng(seed)
    centres = rng.normal(0, 3, (len(CLASSES), size))
    diagnosis = np.repeat(CLASSES, per_class)
    vectors = centres[np.repeat(np.arange(len(CLASSES)), per_class)] + rng.normal(
        0, 1, (len(diagnosis), size)
    )
    lesions = np.array([f"L{i // 2}" for i in range(len(diagnosis))])  # 2 images per lesion
    return vectors, diagnosis, lesions


def test_head_learns_separable_classes():
    vectors, diagnosis, lesions = separable_vectors()
    head = heads.fit(vectors, diagnosis, lesions, cs=(0.1, 1.0), folds=3)
    assert head.classes == CLASSES
    assert head.best_c in (0.1, 1.0) and len(head.cross_validation) == 2
    assert head.c_at_edge  # with only two values tried, the choice is always at an edge
    assert head.trained_parameters == 16 * 7 + 7  # one weight per number and class, plus biases
    predicted = np.asarray(head.classes)[head.predict_proba(vectors).argmax(axis=1)]
    assert (predicted == diagnosis).mean() > 0.95


def test_cross_validation_never_splits_a_lesion(monkeypatch):
    vectors, diagnosis, lesions = separable_vectors()
    seen = []
    original = heads.StratifiedGroupKFold.split

    def spy(self, x, y, groups):
        for train, held_out in original(self, x, y, groups):
            seen.append(set(groups[train]) & set(groups[held_out]))
            yield train, held_out

    monkeypatch.setattr(heads.StratifiedGroupKFold, "split", spy)
    heads.fit(vectors, diagnosis, lesions, cs=(1.0,), folds=3)
    assert seen and all(not common for common in seen)


# --- baseline run ------------------------------------------------------------


def fake_frame():
    vectors, diagnosis, lesions = separable_vectors(per_class=40)
    n = len(diagnosis)
    parts = np.where(np.arange(n) % 5 == 0, "val", "train")
    parts[np.arange(n) % 10 == 3] = "test"
    frame = pd.DataFrame(
        {
            "uid": [f"fake/{i}" for i in range(n)],
            "diagnosis": diagnosis,
            "malignant": np.isin(diagnosis, ["akiec", "bcc", "mel"]),
            "lesion_id": [f"{p}-{les}" for p, les in zip(parts, lesions, strict=True)],
            "centre": np.where(np.arange(n) % 2, "north", "south"),
            "label_source": np.where(np.arange(n) % 3, "histology", "follow_up"),
            "dark_border": np.arange(n) % 4 == 0,
            "split": parts,
        }
    )
    return frame, vectors


def test_baseline_never_uses_the_test_part(monkeypatch):
    frame, vectors = fake_frame()
    vectors[(frame["split"] == "test").to_numpy()] = np.nan  # any use of a test row would fail
    monkeypatch.setattr(baseline.backbones, "cached_vectors", lambda *a, **k: vectors)
    outcome = baseline.run_one("resnet50_in1k", frame, "fake", rounds=20)
    validation = frame[frame["split"] == "val"]
    assert outcome["results"]["all"]["images"] == len(validation)
    assert outcome["predictions"]["uid"].tolist() == validation["uid"].tolist()


def test_baseline_uses_the_part_names_of_the_split():
    from neo.data import split

    frame, _ = fake_frame()
    assert set(frame["split"]) == set(split.PARTS)  # the fake data speaks like the real split


def test_baseline_reports_the_subgroups(monkeypatch):
    frame, vectors = fake_frame()
    monkeypatch.setattr(baseline.backbones, "cached_vectors", lambda *a, **k: vectors)
    outcome = baseline.run_one("resnet50_in1k", frame, "fake", rounds=20)
    groups = outcome["results"]
    assert set(groups) == {
        "all",
        "centre=north",
        "centre=south",
        "dark_border=yes",
        "dark_border=no",
        "histology_only",
    }
    assert (
        groups["centre=north"]["images"] + groups["centre=south"]["images"]
        == (groups["all"]["images"])
    )
    assert groups["all"]["metrics"]["balanced_accuracy"]["value"] > 0.9
    rows = pd.DataFrame(baseline.summary_rows(outcome))
    assert {"backbone", "subgroup", "metric", "value", "low", "high"} <= set(rows.columns)


def test_run_is_recorded_in_mlflow(monkeypatch, tmp_path):
    import mlflow

    monkeypatch.setenv("NEO_DATA_DIR", str(tmp_path))
    frame, vectors = fake_frame()
    monkeypatch.setattr(baseline.backbones, "cached_vectors", lambda *a, **k: vectors)
    outcome = baseline.run_one("resnet50_in1k", frame, "fake", rounds=0)
    run_id = baseline.log_to_mlflow(outcome, "fake", rounds=0)
    run = mlflow.MlflowClient(baseline.tracking_uri()).get_run(run_id)
    assert run.data.params["backbone"] == "resnet50_in1k"
    assert "val_malignant_auc" in run.data.metrics
    assert (tmp_path / "mlruns" / "mlflow.db").is_file()
