"""Calibration, thresholds and "don't know" on small hand-made examples (package M3-P2)."""

import numpy as np
import pandas as pd
import pytest

from neo import calibration


@pytest.fixture
def overconfident():
    """Scores three times too large, with labels drawn from the honest probabilities."""
    rng = np.random.default_rng(0)
    honest = rng.normal(size=(4000, 3)) * 1.5
    chances = calibration.softmax(honest)
    index = np.array([rng.choice(3, p=p) for p in chances])
    return honest * 3, index


def test_putting_the_frequencies_back_undoes_the_logit_adjustment():
    prior = np.array([0.7, 0.2, 0.1])
    original = calibration.softmax(np.array([[2.0, 0.5, -1.0], [0.0, 0.3, 0.1]]))
    balanced = original / prior
    balanced /= balanced.sum(axis=1, keepdims=True)
    found = calibration.softmax(calibration.natural_scores(balanced, prior))
    np.testing.assert_allclose(found, original)


def test_the_temperature_corrects_overconfidence(overconfident):
    scores, index = overconfident
    found = calibration.fit_calibration("temperature", scores, index)
    assert found.temperature == pytest.approx(3, rel=0.1)
    before, after = calibration.softmax(scores), found.probabilities(scores)
    assert calibration.log_loss(after, index) < calibration.log_loss(before, index)
    assert (before.argmax(axis=1) == after.argmax(axis=1)).all()  # the diagnosis never changes


def test_a_richer_calibration_must_gain_enough():
    losses = {"none": 0.500, "temperature": 0.495, "temperature_bias": 0.492}
    assert calibration.choose_version(losses) == "none"
    assert calibration.choose_version({**losses, "temperature": 0.48}) == "temperature"
    assert calibration.choose_version({**losses, "temperature_bias": 0.45}) == "temperature_bias"


def test_calibration_error_by_hand():
    claimed, happened = np.array([0.1, 0.1, 0.9, 0.9]), np.array([0, 0, 1, 0])
    # two groups: |0.1 - 0| and |0.9 - 0.5|
    assert calibration.calibration_error(claimed, happened, bins=2) == pytest.approx(0.25)


def test_the_lower_threshold_by_hand():
    scores = np.arange(1, 20) / 100  # 19 lesions: 5% of 19 + 1 is exactly one
    lesions = np.arange(19).astype(str)
    assert calibration.lower_threshold(scores, lesions, 0.05) == pytest.approx(0.01)
    assert calibration.lower_threshold(scores, lesions, 0.10) == pytest.approx(0.02)
    assert calibration.lower_threshold(scores[:18], lesions[:18], 0.05) == -np.inf


def test_many_pictures_of_a_lesion_count_once():
    scores = np.arange(1, 20) / 100
    lesions = np.arange(19).astype(str)
    repeated = np.repeat(scores, 3), np.repeat(lesions, 3)
    assert calibration.lower_threshold(*repeated, 0.1) == calibration.lower_threshold(
        scores, lesions, 0.1
    )


def test_the_promise_holds_on_new_cases():
    rng = np.random.default_rng(1)
    missed = []
    for _ in range(300):
        known, new = rng.normal(size=150), rng.normal(size=500)
        limit = calibration.lower_threshold(known, np.arange(150).astype(str), 0.05)
        missed.append((new < limit).mean())
    assert 0.035 < np.mean(missed) <= 0.052


def test_three_answers_and_crossing_thresholds():
    found = calibration.Thresholds(0.2, 0.8).answers(np.array([0.1, 0.2, 0.5, 0.8, 0.9]))
    assert found.tolist() == ["not_suspicious", *["dont_know"] * 3, "suspicious"]
    scores = np.r_[np.linspace(0.8, 1, 50), np.linspace(0, 0.2, 50)]
    malignant = np.arange(100) < 50
    with pytest.raises(ValueError):
        calibration.fit_thresholds(scores, malignant, np.arange(100).astype(str))


def test_shares_give_every_lesion_the_same_weight():
    frame = pd.DataFrame(
        {
            "lesion_id": ["a", "a", "a", "b"],
            "malignant": [True] * 4,
            "diagnosis": ["mel"] * 4,
        }
    )
    answers = np.array(["not_suspicious"] * 3 + ["suspicious"], dtype=object)
    by_lesion = calibration.answer_shares(answers, frame)
    by_image = calibration.answer_shares(answers, frame, by_lesion=False)
    assert by_lesion["malignant_not_suspicious"] == pytest.approx(0.5)
    assert by_image["malignant_not_suspicious"] == pytest.approx(0.75)
    found = calibration.with_intervals(answers, frame, rounds=50)["malignant_not_suspicious"]
    assert found["value"] == pytest.approx(0.5) and found["low"] <= 0.5 <= found["high"]


def test_sets_hold_the_true_diagnosis_and_a_rare_one_is_always_listed():
    rng = np.random.default_rng(2)
    diagnosis = np.array(["nv"] * 200 + ["df"] * 5)
    probabilities = np.c_[rng.uniform(size=205), rng.uniform(size=205)]
    lesions = np.arange(205).astype(str)
    limits = calibration.fit_sets(probabilities, diagnosis, lesions, ["nv", "df"])
    assert limits[1] == -np.inf  # five lesions are too few to exclude anything
    frame = pd.DataFrame({"diagnosis": diagnosis, "lesion_id": lesions})
    rows = {
        r["diagnosis"]: r
        for r in calibration.measure_sets(probabilities, limits, frame, ["nv", "df"])
    }
    assert rows["nv"]["coverage"] >= 0.9 and rows["df"]["coverage"] == 1


def test_an_unusual_image_is_far_from_the_training_ones():
    rng = np.random.default_rng(3)
    training = rng.normal(size=(100, 8)) * 0.1 + np.eye(8)[0]
    near, far = np.eye(8)[:1], np.eye(8)[1:2]
    assert calibration.distance_to_training(near, training) < 0.1
    assert calibration.distance_to_training(far, training) > 0.5


def test_the_verdict_checks_the_three_criteria():
    def shares(missed, unknown):
        return {
            "malignant_not_suspicious": {"value": missed, "low": 0.0, "high": missed + 0.02},
            "all_dont_know": {"value": unknown, "low": 0.0, "high": 1.0},
        }

    good = calibration.verdict(shares(0.04, 0.3), 0.5, 0.5)
    assert good["missed_malignant_ok"] and good["unknown_ok"] and good["calibration_ok"]
    assert not good["missed_malignant_interval_ok"]
    bad = calibration.verdict(shares(0.051, 0.31), 0.5, 0.51)
    assert not any(bad[k] for k in ("missed_malignant_ok", "unknown_ok", "calibration_ok"))
