"""Metrics for lesion classification, with confidence intervals.

Two questions are measured:

1. Which of the 7 diagnoses? -> balanced accuracy (the mean of the recall of
   each class, so the 67% of nevi cannot dominate) and the AUC of each class
   against all the others.
2. Malignant or benign? -> the malignancy score is the sum of the
   probabilities of the malignant classes (akiec, bcc, mel). It is measured
   with the AUC, the specificity at 90% and 95% sensitivity (how many benign
   lesions are spared when almost no tumour is missed) and the partial AUC
   above 80% sensitivity (as in the ISIC 2024 challenge, maximum 0.2).

Confidence intervals come from a bootstrap *by lesion*: several images of the
same lesion are not independent, so whole lesions are drawn with replacement.
"""

from __future__ import annotations

import warnings
from collections.abc import Callable

import numpy as np
from sklearn.metrics import balanced_accuracy_score, roc_auc_score, roc_curve

from neo.data.registry import MALIGNANT

DEFAULT_BOOTSTRAP = 1000
DEFAULT_SEED = 2026
SENSITIVITIES = (0.90, 0.95)
PAUC_MIN_SENSITIVITY = 0.80


def malignancy_score(probabilities: np.ndarray, classes: list[str]) -> np.ndarray:
    """Probability that a lesion is malignant: sum of the malignant classes."""
    columns = [i for i, name in enumerate(classes) if name in MALIGNANT]
    return probabilities[:, columns].sum(axis=1)


def specificity_at_sensitivity(malignant: np.ndarray, score: np.ndarray, target: float) -> float:
    """Best specificity among the thresholds that find at least ``target`` of the tumours."""
    fpr, tpr, _ = roc_curve(malignant, score)
    return float(1 - fpr[tpr >= target].min())


def partial_auc(malignant: np.ndarray, score: np.ndarray, min_tpr: float = PAUC_MIN_SENSITIVITY):
    """Area of the ROC curve above the line ``sensitivity = min_tpr``.

    It counts only the region where the model finds most tumours. A perfect
    model gets ``1 - min_tpr`` (0.2), a random one ``(1 - min_tpr) ** 2 / 2`` (0.02).
    """
    fpr, tpr, _ = roc_curve(malignant, score)
    area = 0.0
    for x0, x1, y0, y1 in zip(fpr[:-1], fpr[1:], tpr[:-1], tpr[1:], strict=True):
        low, high = y0 - min_tpr, y1 - min_tpr
        if low >= 0 and high >= 0:
            area += (x1 - x0) * (low + high) / 2
        elif low > 0 or high > 0:  # the segment crosses the line: keep the part above it
            above = max(low, high)
            area += (x1 - x0) * above / (above - min(low, high)) * above / 2
    return float(area)


def point_metrics(
    diagnosis: np.ndarray, probabilities: np.ndarray, classes: list[str]
) -> dict[str, float]:
    """All metrics on one set of images, without confidence intervals."""
    predicted = np.asarray(classes)[probabilities.argmax(axis=1)]
    malignant = np.isin(diagnosis, list(MALIGNANT))
    score = malignancy_score(probabilities, classes)
    with warnings.catch_warnings():
        # In a small subgroup a class may be predicted without being present: that is expected.
        warnings.simplefilter("ignore", UserWarning)
        result = {"balanced_accuracy": float(balanced_accuracy_score(diagnosis, predicted))}
    for index, name in enumerate(classes):
        positive = diagnosis == name
        if 0 < positive.sum() < len(positive):
            result[f"auc_{name}"] = float(roc_auc_score(positive, probabilities[:, index]))
    if 0 < malignant.sum() < len(malignant):
        result["malignant_auc"] = float(roc_auc_score(malignant, score))
        for target in SENSITIVITIES:
            value = specificity_at_sensitivity(malignant, score, target)
            result[f"specificity_at_sensitivity_{round(target * 100)}"] = value
        result["malignant_pauc_80"] = partial_auc(malignant, score)
    return result


def bootstrap(
    metric: Callable[[np.ndarray], dict[str, float]],
    lesions: np.ndarray,
    rounds: int = DEFAULT_BOOTSTRAP,
    seed: int = DEFAULT_SEED,
) -> dict[str, tuple[float, float]]:
    """95% percentile interval of each metric, drawing whole lesions with replacement.

    ``metric`` receives the row indices of one resample. A metric that cannot
    be computed on a resample (e.g. a class missing) is left out of that round.
    """
    rng = np.random.default_rng(seed)
    unique, inverse = np.unique(lesions, return_inverse=True)
    rows_of = [np.flatnonzero(inverse == i) for i in range(len(unique))]
    values: dict[str, list[float]] = {}
    for _ in range(rounds):
        drawn = rng.integers(0, len(unique), len(unique))
        rows = np.concatenate([rows_of[i] for i in drawn])
        for name, value in metric(rows).items():
            values.setdefault(name, []).append(value)
    return {
        name: (float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5)))
        for name, v in values.items()
    }


def evaluate(
    diagnosis: np.ndarray,
    probabilities: np.ndarray,
    classes: list[str],
    lesions: np.ndarray,
    rounds: int = DEFAULT_BOOTSTRAP,
    seed: int = DEFAULT_SEED,
) -> dict[str, dict[str, float]]:
    """Each metric with its value and 95% interval.

    Example: ``{"malignant_auc": {"value": 0.9, "low": 0.88, "high": 0.92}}``.
    """
    diagnosis = np.asarray(diagnosis)
    values = point_metrics(diagnosis, probabilities, classes)
    if rounds == 0:
        return {name: {"value": v, "low": np.nan, "high": np.nan} for name, v in values.items()}
    intervals = bootstrap(
        lambda rows: point_metrics(diagnosis[rows], probabilities[rows], classes),
        np.asarray(lesions),
        rounds,
        seed,
    )
    return {
        name: {"value": v, "low": intervals[name][0], "high": intervals[name][1]}
        for name, v in values.items()
    }


def paired_difference(
    diagnosis: np.ndarray,
    probabilities_a: np.ndarray,
    probabilities_b: np.ndarray,
    classes: list[str],
    lesions: np.ndarray,
    rounds: int = DEFAULT_BOOTSTRAP,
    seed: int = DEFAULT_SEED,
) -> dict[str, dict[str, float]]:
    """Difference A - B of each metric on the same images, with a paired bootstrap by lesion.

    In every round the *same* lesions are drawn for both models, so what the
    two have in common (easy and hard images) cancels out and only their
    difference varies. ``share_a_better`` is the fraction of rounds where A is
    ahead: close to 1 or 0 means a consistent difference, close to 0.5 none.
    """
    diagnosis = np.asarray(diagnosis)
    first = point_metrics(diagnosis, probabilities_a, classes)
    second = point_metrics(diagnosis, probabilities_b, classes)
    names = [name for name in first if name in second]
    rng = np.random.default_rng(seed)
    unique, inverse = np.unique(np.asarray(lesions), return_inverse=True)
    rows_of = [np.flatnonzero(inverse == i) for i in range(len(unique))]
    differences: dict[str, list[float]] = {name: [] for name in names}
    for _ in range(rounds):
        drawn = rng.integers(0, len(unique), len(unique))
        rows = np.concatenate([rows_of[i] for i in drawn])
        a = point_metrics(diagnosis[rows], probabilities_a[rows], classes)
        b = point_metrics(diagnosis[rows], probabilities_b[rows], classes)
        for name in names:
            if name in a and name in b:
                differences[name].append(a[name] - b[name])
    result = {}
    for name in names:
        values = np.asarray(differences[name])
        result[name] = {
            "difference": first[name] - second[name],
            "low": float(np.percentile(values, 2.5)) if len(values) else np.nan,
            "high": float(np.percentile(values, 97.5)) if len(values) else np.nan,
            "share_a_better": float((values > 0).mean()) if len(values) else np.nan,
        }
    return result
