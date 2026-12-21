"""Tests for the heads of package P4d and the paired comparison. Small invented
data only: nothing is downloaded and the real images are never read."""

import numpy as np
import pandas as pd
import pytest

from neo import head_study, metrics, probes
from tests.test_baseline import CLASSES, fake_frame, separable_vectors

# On 210 invented vectors the real MLP settings make only a few updates; these learn quickly.
QUICK = {
    "mlp": {"hidden": 64, "epochs": 100, "learning_rate": 1e-3},
    "tabpfn": {"n_estimators": 1, "device": "cpu"},
}
HAS_TABPFN = probes.tabpfn_weights().is_file()


@pytest.mark.parametrize("name", sorted(set(probes.PROBES) - probes.TOKEN_HEADS))
def test_every_head_gives_probabilities_and_learns(name):
    if name == "tabpfn" and not HAS_TABPFN:
        pytest.skip("TabPFN-2.5 weights not downloaded")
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
    # one report after each fold of each setting
    assert seen == [(n, total, f, 3) for n in range(1, total + 1) for f in (1, 2, 3)]


def hidden_signal_tokens(per_class=30, tokens=12, size=16, seed=0):
    """Invented tokens: noise everywhere, except token 5, which says the class."""
    rng = np.random.default_rng(seed)
    diagnosis = np.repeat(CLASSES, per_class)
    array = rng.normal(size=(len(diagnosis), tokens, size)).astype(np.float32)
    centres = rng.normal(scale=4.0, size=(len(CLASSES), size))
    array[:, 5, :] += centres[np.searchsorted(CLASSES, diagnosis)]
    return array, diagnosis


def test_token_set_selects_images_without_copying():
    array, _ = hidden_signal_tokens(per_class=2)
    tokens = probes.TokenSet.from_array(array, device="cpu")
    mask = np.arange(len(array)) % 3 == 0
    part = tokens[mask][[1, 0]]
    assert part.shape == (2, *array.shape[1:])
    assert part.tokens is tokens.tokens  # the same memory, only the positions change
    expected = array[mask][[1, 0]].astype(np.float16).astype(np.float32)
    assert np.allclose(part.batch(np.arange(2)).numpy(), expected)


def test_attentive_head_learns_and_looks_at_the_informative_token():
    array, diagnosis = hidden_signal_tokens()
    tokens = probes.TokenSet.from_array(array, device="cpu")
    model = probes.AttentiveProbe(queries=4, epochs=60, learning_rate=3e-3, batch_size=64)
    model.fit(tokens, diagnosis)
    probabilities = model.predict_proba(tokens)
    assert probabilities.shape == (len(diagnosis), 7)
    assert np.allclose(probabilities.sum(axis=1), 1.0, atol=1e-5)
    assert (model.predict(tokens) == diagnosis).mean() > 0.9
    weights = model.attention(tokens)  # images x queries x tokens
    assert weights.shape == (len(diagnosis), 4, array.shape[1])
    # on average the queries give token 5 far more than its fair share (1/12)
    assert weights[:, :, 5].mean() > 3 / array.shape[1]
    assert probes.learned_numbers(model) > 0


def test_attentive_head_is_reproducible_with_the_same_seed():
    array, diagnosis = hidden_signal_tokens(per_class=10)
    settings = {"queries": 2, "epochs": 3, "batch_size": 32}
    a = probes.AttentiveProbe(**settings).fit(array, diagnosis).predict_proba(array)
    b = probes.AttentiveProbe(**settings).fit(array, diagnosis).predict_proba(array)
    assert np.allclose(a, b)


def test_smaller_attentive_head_learns_with_fewer_numbers_and_several_seeds():
    array, diagnosis = hidden_signal_tokens()
    settings = {"queries": 4, "epochs": 60, "learning_rate": 3e-3, "batch_size": 64}
    full = probes.AttentiveProbe(**settings).fit(array, diagnosis)
    small = probes.AttentiveProbe(shrink=4, seeds=2, **settings).fit(array, diagnosis)
    assert len(small.networks_) == 2
    assert probes.learned_numbers(small) < probes.learned_numbers(full)
    probabilities = small.predict_proba(array)
    assert np.allclose(probabilities.sum(axis=1), 1.0, atol=1e-5)
    assert (small.predict(array) == diagnosis).mean() > 0.9


def test_level_three_is_compared_with_levels_one_and_two():
    keys = ["panderm_large", "panderm_large+clsmean"]
    keys += ["panderm_large+tokens", "dinov2_vitl14+tokens"]
    pairs = head_study.pairs_to_compare(keys, ["logistic", "mlp", "attentive"])
    for other in ("panderm_large", "panderm_large+clsmean"):
        for head in ("logistic", "logistic_la", "mlp"):
            assert (("panderm_large+tokens", "attentive"), (other, head)) in pairs
    assert (("panderm_large+tokens", "attentive"), ("dinov2_vitl14+tokens", "attentive")) in pairs
    assert (("panderm_large+tokens", "attentive_reg"), ("panderm_large", "logistic_la")) in pairs
    second, first = ("panderm_large+tokens", "attentive_reg"), ("panderm_large+tokens", "attentive")
    assert (second, first) in pairs


def test_vector_heads_and_token_heads_are_not_mixed():
    with pytest.raises(SystemExit):
        head_study.main(["ham10000", "--heads", "attentive", "--no-mlflow"])
    with pytest.raises(SystemExit):
        head_study.main(["ham10000", "--features", "tokens", "--heads", "mlp", "--no-mlflow"])


def test_tabpfn_refuses_tables_wider_than_it_was_built_for():
    vectors = np.zeros((14, probes.TABPFN_MAX_FEATURES + 1))
    with pytest.raises(ValueError, match="at most"):
        probes.TabPFNHead().fit(vectors, np.repeat(CLASSES, 2))


def test_settings_become_plain_values_that_json_can_write():
    import json

    values = [np.bool_(True), np.int64(3), np.float64(0.5), float("nan")]
    plain = [probes._plain(v) for v in values]
    assert plain == [True, 3, 0.5, None]
    assert type(plain[0]) is bool
    json.dumps(plain)
