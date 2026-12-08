"""The trained part of a baseline: a linear head on frozen backbone vectors.

The head is a multinomial logistic regression: one weight per vector number
and per class, plus one bias per class. Before it, every number of the vector
is standardised (mean 0, standard deviation 1) on the training images.

Classes are weighted by the inverse of their frequency ("balanced"), so the
rare classes (df, vasc: about 1% each) count as much as the nevi.

The regularisation strength ``C`` is chosen by cross-validation *inside the
training part only*, with folds by lesion: the validation part stays unseen
until the final measurement and the test part is never used here.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import StandardScaler

# Smaller C = stronger regularisation (weights kept closer to zero).
DEFAULT_CS = (0.0001, 0.0003, 0.001, 0.003, 0.01, 0.03, 0.1, 1.0)
DEFAULT_FOLDS = 5
DEFAULT_SEED = 2026
MAX_ITERATIONS = 5000


@dataclass
class FittedHead:
    """A head trained on all the training images, and how ``C`` was chosen."""

    model: Pipeline
    classes: list[str]
    best_c: float
    cross_validation: pd.DataFrame  # one row per C: mean and spread of the fold scores

    @property
    def c_at_edge(self) -> bool:
        """True when the best C is the smallest or largest tried: the range may be too narrow."""
        tried = self.cross_validation["C"]
        return self.best_c in (tried.min(), tried.max())

    @property
    def trained_parameters(self) -> int:
        regression = self.model[-1]
        return int(regression.coef_.size + regression.intercept_.size)

    def predict_proba(self, vectors: np.ndarray) -> np.ndarray:
        return self.model.predict_proba(vectors)


def make_head(c: float) -> Pipeline:
    return make_pipeline(
        StandardScaler(),
        LogisticRegression(C=c, class_weight="balanced", max_iter=MAX_ITERATIONS),
    )


def fit(
    vectors: np.ndarray,
    diagnosis: np.ndarray,
    lesions: np.ndarray,
    cs: tuple[float, ...] = DEFAULT_CS,
    folds: int = DEFAULT_FOLDS,
    seed: int = DEFAULT_SEED,
) -> FittedHead:
    """Choose ``C`` by cross-validation by lesion (balanced accuracy), then train on everything."""
    # Imported here so that the metrics module does not depend on this one.
    from sklearn.metrics import balanced_accuracy_score

    splitter = StratifiedGroupKFold(n_splits=folds, shuffle=True, random_state=seed)
    fold_rows = list(splitter.split(vectors, diagnosis, groups=lesions))
    rows = []
    for c in cs:
        scores = []
        for train, held_out in fold_rows:
            head = make_head(c).fit(vectors[train], diagnosis[train])
            predicted = head.predict(vectors[held_out])
            scores.append(balanced_accuracy_score(diagnosis[held_out], predicted))
        rows.append({"C": c, "balanced_accuracy": np.mean(scores), "std": np.std(scores)})
    table = pd.DataFrame(rows)
    best_c = float(table.loc[table["balanced_accuracy"].idxmax(), "C"])
    model = make_head(best_c).fit(vectors, diagnosis)
    return FittedHead(model, [str(c) for c in model.classes_], best_c, table)
