"""Calibration, thresholds and "I don't know" (package M3-P2, plan in docs/31_piano_M3_P2.md).

    neo-calibrate            # about a minute: fits on validation, checks on ISIC 2018

The model is the one chosen in M3-P1 (frozen PanDerm + ``logistic_la``). Nothing is
trained here. Every setting is fitted on the HAM10000 validation part and then checked
on ISIC 2018 without changes. The HAM10000 test part is never read.

Three steps:

    probabilities   put the class frequencies back, then correct over-confidence
    answers         two thresholds on the malignancy score: "not suspicious",
                    "don't know", "suspicious" (conformal, separate for malignant and benign)
    unusual images  far from every training image: the answer becomes "don't know"
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from sklearn.model_selection import StratifiedGroupKFold

from neo import backbones, final_models, metrics, probes
from neo.baseline import RESULTS_DIR
from neo.data import registry
from neo.heads import DEFAULT_FOLDS, DEFAULT_SEED

BACKBONE = "panderm_large"
LORA = "panderm_large_lora_lr0.0003_seed2026"
MISSED_MALIGNANT = 0.05  # largest share of malignant lesions answered "not suspicious"
FALSE_ALARMS = 0.05  # largest share of benign lesions answered "suspicious"
MAX_UNKNOWN = 0.30  # largest share of lesions answered "don't know"
SET_ERROR = 0.10  # the sets of possible diagnoses hold the true one in 90% of the cases
NEIGHBOURS = 16
UNUSUAL_PERCENTILE = 99
NEEDED_GAIN = 0.01  # log-loss a richer calibration must gain to replace a simpler one
BINS = 15
VERSIONS = ("none", "temperature", "temperature_bias")  # from the simplest to the richest
ANSWERS = ("not_suspicious", "dont_know", "suspicious")
NOT_SUSPICIOUS, DONT_KNOW, SUSPICIOUS = ANSWERS
# Images the model has never seen the like of: only the share of "don't know" is reported.
UNSEEN = {
    "bcn20000_scc": ("bcn20000", "scc"),
    "ddi_clinical": ("ddi", None),
    "ddi2_clinical": ("ddi2", None),
}


# --- Probabilities ---------------------------------------------------------------


def natural_scores(balanced: np.ndarray, prior: np.ndarray) -> np.ndarray:
    """Class scores with the training frequencies put back (undoes the logit adjustment)."""
    return np.log(np.clip(balanced, 1e-12, 1.0)) + np.log(prior)


def softmax(scores: np.ndarray) -> np.ndarray:
    shifted = np.exp(scores - scores.max(axis=1, keepdims=True))
    return shifted / shifted.sum(axis=1, keepdims=True)


@dataclass
class Calibration:
    version: str
    temperature: float
    bias: np.ndarray

    def probabilities(self, scores: np.ndarray) -> np.ndarray:
        return softmax(scores / self.temperature + self.bias)


def log_loss(probabilities: np.ndarray, index: np.ndarray) -> float:
    picked = probabilities[np.arange(len(index)), index]
    return float(-np.log(np.clip(picked, 1e-12, 1.0)).mean())


def fit_calibration(version: str, scores: np.ndarray, index: np.ndarray) -> Calibration:
    """Fit one version by log-loss. The bias of the first class is fixed at zero."""
    if version not in VERSIONS:
        raise ValueError(f"Unknown version '{version}'. Available: {VERSIONS}")
    classes = scores.shape[1]
    if version == "none":
        return Calibration(version, 1.0, np.zeros(classes))

    def build(values: np.ndarray) -> Calibration:
        bias = np.zeros(classes)
        if version == "temperature_bias":
            bias[1:] = values[1:]
        return Calibration(version, float(np.exp(values[0])), bias)

    start = np.zeros(classes if version == "temperature_bias" else 1)
    found = minimize(
        lambda values: log_loss(build(values).probabilities(scores), index), start, method="BFGS"
    )
    return build(found.x)


def choose_version(losses: dict[str, float]) -> str:
    """A richer version replaces a simpler one only if it gains at least ``NEEDED_GAIN``."""
    chosen = VERSIONS[0]
    for version in VERSIONS[1:]:
        if losses[chosen] - losses[version] >= NEEDED_GAIN:
            chosen = version
    return chosen


def cross_validated_losses(scores, diagnosis, lesions, classes) -> dict[str, float]:
    """Log-loss of every version on folds it was not fitted on, divided by lesion."""
    index = np.array([list(classes).index(d) for d in diagnosis])
    splitter = StratifiedGroupKFold(DEFAULT_FOLDS, shuffle=True, random_state=DEFAULT_SEED)
    folds = list(splitter.split(scores, diagnosis, groups=lesions))
    losses = {}
    for version in VERSIONS:
        found = np.zeros_like(scores)
        for fitted, held in folds:
            calibration = fit_calibration(version, scores[fitted], index[fitted])
            found[held] = calibration.probabilities(scores[held])
        losses[version] = log_loss(found, index)
    return losses


def reliability(claimed: np.ndarray, happened: np.ndarray, bins: int = BINS) -> pd.DataFrame:
    """Claimed probability against what happened, in groups with the same number of cases."""
    groups = np.array_split(np.argsort(claimed, kind="stable"), bins)
    rows = [
        {"claimed": claimed[g].mean(), "happened": happened[g].mean(), "images": len(g)}
        for g in groups
        if len(g)
    ]
    return pd.DataFrame(rows)


def calibration_error(claimed: np.ndarray, happened: np.ndarray, bins: int = BINS) -> float:
    """Expected calibration error: mean distance between claimed and happened."""
    table = reliability(claimed, happened, bins)
    gaps = (table["claimed"] - table["happened"]).abs()
    return float(np.average(gaps, weights=table["images"]))


# --- Answers ---------------------------------------------------------------------


def lesion_weights(lesions: np.ndarray) -> np.ndarray:
    """One lesion counts one, however many pictures it has."""
    _, inverse, counts = np.unique(lesions, return_inverse=True, return_counts=True)
    return 1.0 / counts[inverse]


def lower_threshold(scores: np.ndarray, lesions: np.ndarray, error: float) -> float:
    """Highest threshold that leaves at most ``error`` of new cases below it.

    Split conformal prediction with lesions of equal weight: the new case is
    counted as if it were below, which corrects for the limited number of cases.
    Returns minus infinity when there are too few lesions to promise anything.
    """
    weights = lesion_weights(lesions)
    total = weights.sum()
    candidates = np.unique(scores)
    below = np.array([weights[scores < c].sum() for c in candidates])
    allowed = candidates[(below + 1) / (total + 1) <= error + 1e-12]
    return float(allowed.max()) if len(allowed) else -np.inf


@dataclass
class Thresholds:
    low: float
    high: float

    def answers(self, scores: np.ndarray) -> np.ndarray:
        found = np.full(len(scores), DONT_KNOW, dtype=object)
        found[scores < self.low] = NOT_SUSPICIOUS
        found[scores > self.high] = SUSPICIOUS
        return found


def fit_thresholds(
    scores: np.ndarray,
    malignant: np.ndarray,
    lesions: np.ndarray,
    missed: float = MISSED_MALIGNANT,
    alarms: float = FALSE_ALARMS,
) -> Thresholds:
    low = lower_threshold(scores[malignant], lesions[malignant], missed)
    high = -lower_threshold(-scores[~malignant], lesions[~malignant], alarms)
    if low > high:
        raise ValueError("The two thresholds cross: there is no uncertain zone to report.")
    return Thresholds(low, high)


def share(chosen: np.ndarray, weights: np.ndarray) -> float:
    return float(np.average(chosen, weights=weights)) if len(chosen) else float("nan")


def answer_shares(answers: np.ndarray, frame: pd.DataFrame, by_lesion: bool = True) -> dict:
    """Share of each answer among all, malignant, benign and melanoma cases."""
    weights = lesion_weights(frame["lesion_id"].to_numpy()) if by_lesion else np.ones(len(frame))
    malignant = frame["malignant"].to_numpy(dtype=bool)
    groups = {
        "all": np.ones(len(frame), dtype=bool),
        "malignant": malignant,
        "benign": ~malignant,
        "melanoma": (frame["diagnosis"] == "mel").to_numpy(),
    }
    return {
        f"{group}_{answer}": share(answers[rows] == answer, weights[rows])
        for group, rows in groups.items()
        for answer in ANSWERS
    }


def with_intervals(answers: np.ndarray, frame: pd.DataFrame, rounds: int) -> dict:
    """Shares by lesion with 95% intervals (bootstrap by lesion, thresholds fixed)."""
    weights = lesion_weights(frame["lesion_id"].to_numpy())
    malignant = frame["malignant"].to_numpy(dtype=bool)
    melanoma = (frame["diagnosis"] == "mel").to_numpy()
    groups = {"all": None, "malignant": malignant, "benign": ~malignant, "melanoma": melanoma}

    def measure(rows: np.ndarray) -> dict[str, float]:
        found = {}
        for group, member in groups.items():
            kept = rows if member is None else rows[member[rows]]
            for answer in ANSWERS:
                found[f"{group}_{answer}"] = share(answers[kept] == answer, weights[kept])
        return found

    intervals = metrics.bootstrap(measure, frame["lesion_id"].to_numpy(), rounds)
    return {
        name: {"value": value, "low": intervals[name][0], "high": intervals[name][1]}
        for name, value in measure(np.arange(len(frame))).items()
    }


# --- Sets of possible diagnoses -----------------------------------------------------


def fit_sets(probabilities, diagnosis, lesions, classes, error: float = SET_ERROR) -> np.ndarray:
    """One threshold per diagnosis, from the cases that truly have it."""
    limits = []
    for column, name in enumerate(classes):
        rows = diagnosis == name
        limits.append(lower_threshold(probabilities[rows, column], lesions[rows], error))
    return np.array(limits)


def measure_sets(probabilities, limits, frame: pd.DataFrame, classes) -> list[dict]:
    """How often the set holds the true diagnosis, and how many diagnoses it lists."""
    inside = probabilities >= limits
    diagnosis = frame["diagnosis"].to_numpy()
    index = np.array([list(classes).index(d) for d in diagnosis])
    held, size = inside[np.arange(len(index)), index], inside.sum(axis=1)
    weights = lesion_weights(frame["lesion_id"].to_numpy())
    rows = []
    for name in ("all", *classes):
        kept = np.ones(len(index), dtype=bool) if name == "all" else diagnosis == name
        rows.append(
            {
                "diagnosis": name,
                "images": int(kept.sum()),
                "coverage": share(held[kept], weights[kept]),
                "mean_size": share(size[kept], weights[kept]),
                "empty": share(size[kept] == 0, weights[kept]),
            }
        )
    return rows


# --- Unusual images --------------------------------------------------------------


def distance_to_training(vectors: np.ndarray, training: np.ndarray, k: int = NEIGHBOURS):
    """Mean cosine distance to the ``k`` nearest training images."""

    def unit(x: np.ndarray) -> np.ndarray:
        return x / np.linalg.norm(x, axis=1, keepdims=True)

    similarity = unit(vectors.astype(np.float32)) @ unit(training.astype(np.float32)).T
    return 1 - np.partition(similarity, -k, axis=1)[:, -k:].mean(axis=1)


# --- The whole package -------------------------------------------------------------


def verdict(shares: dict, plain_loss: float, chosen_loss: float) -> dict:
    """The three success criteria of the plan, on ISIC 2018."""
    missed, unknown = shares["malignant_not_suspicious"], shares["all_dont_know"]
    return {
        "missed_malignant": missed["value"],
        "missed_malignant_ok": bool(missed["value"] <= MISSED_MALIGNANT),
        "missed_malignant_interval_ok": bool(missed["high"] <= MISSED_MALIGNANT),
        "unknown": unknown["value"],
        "unknown_ok": bool(unknown["value"] <= MAX_UNKNOWN),
        "calibration_ok": bool(chosen_loss <= plain_loss),
    }


def run(rounds: int) -> dict[str, pd.DataFrame | dict]:
    everything, sets = final_models.load_sets()
    train = (everything["split"] == "train").to_numpy()
    valid = (everything["split"] == "val").to_numpy()
    vectors = backbones.cached_vectors(
        BACKBONE, everything.drop(columns=["split"]), final_models.SOURCE
    )
    settings = final_models.chosen_head_settings(BACKBONE, "logistic_la")
    head = probes.get_probe("logistic_la").build(**settings)
    head.fit(vectors[train], everything.loc[train, "diagnosis"].to_numpy())
    classes = [str(c) for c in head.classes_]
    prior = np.exp(head.log_prior_)
    isic = backbones.cached_vectors(BACKBONE, sets["isic2018"], final_models.CONFIRMATION)
    vectors_of = {"validation": vectors[valid], "isic2018": isic}
    balanced, scores, malignancy, index = {}, {}, {}, {}
    for which, frame in sets.items():
        balanced[which] = head.predict_proba(vectors_of[which])
        saved, names = final_models.read_predictions(final_models.REFERENCE, which, frame)
        if names != classes or not np.allclose(saved, balanced[which], atol=1e-6):
            raise ValueError(f"The model does not reproduce its predictions on {which}.")
        scores[which] = natural_scores(balanced[which], prior)
        malignancy[which] = metrics.malignancy_score(balanced[which], classes)
        index[which] = np.array([classes.index(d) for d in frame["diagnosis"]])

    # 1. Probabilities
    frame = sets["validation"]
    diagnosis, lesions = frame["diagnosis"].to_numpy(), frame["lesion_id"].to_numpy()
    losses = cross_validated_losses(scores["validation"], diagnosis, lesions, classes)
    chosen = choose_version(losses)
    fitted = {v: fit_calibration(v, scores["validation"], index["validation"]) for v in VERSIONS}
    quality, curves, plain = [], [], {}
    for which, table in sets.items():
        malignant = table["malignant"].to_numpy(dtype=bool)
        readings = {v: c.probabilities(scores[which]) for v, c in fitted.items()}
        readings = {"equal_frequencies": balanced[which], **readings}
        for version, found in readings.items():
            risk = metrics.malignancy_score(found, classes)
            right = found.argmax(axis=1) == index[which]
            loss = log_loss(found, index[which])
            plain[which, version] = loss
            quality.append(
                {
                    "version": version,
                    "set": which,
                    "log_loss": loss,
                    "ece_diagnosis": calibration_error(found.max(axis=1), right),
                    "ece_malignant": calibration_error(risk, malignant),
                }
            )
            if version in ("equal_frequencies", "none", chosen):
                curve = reliability(risk, malignant)
                curves.append(curve.assign(version=version, set=which))

    # 2. and 3. Answers, with the unusual images
    thresholds = fit_thresholds(
        malignancy["validation"], frame["malignant"].to_numpy(dtype=bool), lesions
    )
    limits = fit_sets(balanced["validation"], diagnosis, lesions, classes)
    far = {w: distance_to_training(v, vectors[train]) for w, v in vectors_of.items()}
    far_limit = float(np.percentile(far["validation"], UNUSUAL_PERCENTILE))

    def complete(risk: np.ndarray, distance: np.ndarray) -> np.ndarray:
        found = thresholds.answers(risk)
        found[distance > far_limit] = DONT_KNOW
        return found

    answers, listed, final = [], [], {}
    for which, table in sets.items():
        for rule, found in (
            ("thresholds", thresholds.answers(malignancy[which])),
            ("complete", complete(malignancy[which], far[which])),
        ):
            shares = with_intervals(found, table, rounds)
            by_image = answer_shares(found, table, by_lesion=False)
            answers += [
                {
                    "model": final_models.REFERENCE,
                    "rule": rule,
                    "set": which,
                    "share": name,
                    **values,
                    "by_image": by_image[name],
                }
                for name, values in shares.items()
            ]
            final[which, rule] = shares
        listed += [
            {"set": which, **r} for r in measure_sets(balanced[which], limits, table, classes)
        ]

    # 4. The same two thresholds for LoRA (descriptive)
    lora = {
        w: metrics.malignancy_score(*final_models.read_predictions(LORA, w, t))
        for w, t in sets.items()
    }
    other = fit_thresholds(lora["validation"], frame["malignant"].to_numpy(dtype=bool), lesions)
    for which, table in sets.items():
        found = other.answers(lora[which])
        by_image = answer_shares(found, table, by_lesion=False)
        answers += [
            {"model": LORA, "rule": "thresholds", "set": which, "share": name, **values}
            | {"by_image": by_image[name]}
            for name, values in with_intervals(found, table, rounds).items()
        ]

    # Images the model has never seen the like of: only the share of "don't know"
    unseen = [
        {"images_of": w, "images": len(d), "unusual": float((d > far_limit).mean())}
        | {"dont_know": float((complete(malignancy[w], d) == DONT_KNOW).mean())}
        for w, d in far.items()
    ]
    for name, (source, only) in UNSEEN.items():
        table = registry.load(source)
        found = backbones.cached_vectors(BACKBONE, table, source)
        if only is not None:
            found = found[(table["diagnosis"] == only).to_numpy()]
        distance = distance_to_training(found, vectors[train])
        risk = metrics.malignancy_score(head.predict_proba(found), classes)
        unseen.append(
            {
                "images_of": name,
                "images": len(found),
                "unusual": float((distance > far_limit).mean()),
                "dont_know": float((complete(risk, distance) == DONT_KNOW).mean()),
            }
        )

    summary = {
        "cross_validated_log_loss": losses,
        "chosen_calibration": chosen,
        "temperature": fitted[chosen].temperature,
        "bias": dict(zip(classes, fitted[chosen].bias.tolist(), strict=True)),
        "low_threshold": thresholds.low,
        "high_threshold": thresholds.high,
        "lora_low_threshold": other.low,
        "lora_high_threshold": other.high,
        "set_limits": dict(zip(classes, limits.tolist(), strict=True)),
        "unusual_distance": far_limit,
        "isic2018": verdict(
            final["isic2018", "complete"], plain["isic2018", "none"], plain["isic2018", chosen]
        ),
    }
    return {
        "calibration_quality": pd.DataFrame(quality),
        "calibration_curves": pd.concat(curves, ignore_index=True),
        "calibration_answers": pd.DataFrame(answers),
        "calibration_sets": pd.DataFrame(listed),
        "calibration_unseen": pd.DataFrame(unseen),
        "calibration_summary": summary,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--bootstrap", type=int, default=metrics.DEFAULT_BOOTSTRAP)
    arguments = parser.parse_args(argv)
    for name, result in run(arguments.bootstrap).items():
        if isinstance(result, dict):
            text = json.dumps(result, indent=2)
            (RESULTS_DIR / f"{name}.json").write_text(text + "\n")
        else:
            result.to_csv(RESULTS_DIR / f"{name}.csv", index=False)
            text = result.round(4).to_string(index=False)
        print(f"\n{name}\n{text}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
