"""Heads ("probes") of package P4d: several ways to read the same frozen vectors.

Every head is a scikit-learn classifier with ``fit`` and ``predict_proba``, so
the same code chooses its settings and measures it (``neo/head_study.py``).

    logistic      standardise + logistic regression, balanced classes (the P4a/P4b head)
    logistic_la   logistic regression without class weights + logit adjustment
    mlp           a small neural network with one hidden layer (PyTorch)
    knn           k nearest neighbours, cosine similarity, weighted votes
    prototypes    one mean vector per class, cosine similarity
    svm_rbf       support vector machine with a curved (RBF) boundary
    boosting      gradient boosting of small trees
    attentive     attentive probe on all the tokens of a vision transformer (level 3)
    tabpfn        TabPFN-2.5: a pre-trained transformer that classifies a table in one pass

Settings are chosen by cross-validation *inside the training part only*,
with folds by lesion, by the lowest *balanced log-loss*: the log-loss of each
class averaged with equal weight, so rare classes count as much as nevi, and
a head is rewarded both for the right answer and for honest probabilities.
Every head gets at most ``MAX_SETTINGS`` combinations of settings.

The attentive head does not read one vector per image but every token
(class token and patch tokens). Its input is a ``TokenSet``: the tokens of all
images kept once in memory, which can be indexed like an array.
"""

from __future__ import annotations

import itertools
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from joblib import Parallel, delayed
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from neo import device as devices
from neo.heads import DEFAULT_CS, DEFAULT_FOLDS, DEFAULT_SEED, MAX_ITERATIONS

MAX_SETTINGS = 24  # the same budget for every head
PROBABILITY_FLOOR = 1e-6  # no class gets exactly zero probability


def balanced_log_loss(diagnosis: np.ndarray, probabilities: np.ndarray, classes) -> float:
    """Mean over classes of the mean ``-log p(true class)`` inside each class."""
    classes = list(classes)
    index = np.array([classes.index(d) for d in diagnosis])
    picked = np.clip(probabilities[np.arange(len(index)), index], PROBABILITY_FLOOR, 1.0)
    losses = [-np.log(picked[index == k]).mean() for k in np.unique(index)]
    return float(np.mean(losses))


def class_balance_weights(diagnosis: np.ndarray, classes: np.ndarray) -> np.ndarray:
    """Weight of each class, inversely proportional to its frequency (mean weight 1)."""
    counts = np.array([(diagnosis == c).sum() for c in classes], dtype=float)
    return len(diagnosis) / (len(classes) * counts)


def _normalise_rows(probabilities: np.ndarray) -> np.ndarray:
    probabilities = np.clip(probabilities, PROBABILITY_FLOOR, None)
    return probabilities / probabilities.sum(axis=1, keepdims=True)


def _softmax(scores: np.ndarray) -> np.ndarray:
    scores = scores - scores.max(axis=1, keepdims=True)
    exp = np.exp(scores)
    return exp / exp.sum(axis=1, keepdims=True)


class _CosineSpace:
    """Centre the vectors on the training mean, then give them length 1."""

    def fit(self, vectors: np.ndarray) -> _CosineSpace:
        self.mean_ = vectors.mean(axis=0)
        return self

    def transform(self, vectors: np.ndarray) -> np.ndarray:
        centred = vectors - self.mean_
        return centred / np.linalg.norm(centred, axis=1, keepdims=True).clip(1e-12)


class LogitAdjustedLogistic(ClassifierMixin, BaseEstimator):
    """Logistic regression trained on the true class frequencies, adjusted at prediction.

    Logit adjustment (Menon et al., ICLR 2021) subtracts ``tau * log(prior)``
    from each class score, which favours the rare classes; ``tau = 1`` aims at
    the best balanced error.
    """

    def __init__(self, C: float = 1.0, tau: float = 1.0):
        self.C = C
        self.tau = tau

    def fit(self, vectors, diagnosis):
        self.model_ = make_pipeline(
            StandardScaler(), LogisticRegression(C=self.C, max_iter=MAX_ITERATIONS)
        ).fit(vectors, diagnosis)
        self.classes_ = self.model_.classes_
        counts = np.array([(diagnosis == c).sum() for c in self.classes_], dtype=float)
        self.log_prior_ = np.log(counts / counts.sum())
        return self

    def predict_proba(self, vectors):
        scores = self.model_.decision_function(vectors) - self.tau * self.log_prior_
        return _softmax(scores)

    def predict(self, vectors):
        return self.classes_[self.predict_proba(vectors).argmax(axis=1)]

    def learned_numbers(self) -> int:
        regression = self.model_[-1]
        return int(regression.coef_.size + regression.intercept_.size)


class MLPHead(ClassifierMixin, BaseEstimator):
    """Standardise, dropout on the input, one hidden layer (GELU, dropout), then 7 outputs.

    Trained with AdamW on the class-weighted cross-entropy, in mini-batches of
    256, on the CPU (small and reproducible). ``seeds`` networks are trained
    with different starting points and their probabilities are averaged.
    """

    def __init__(
        self,
        hidden: int = 512,
        dropout: float = 0.3,
        input_dropout: float = 0.0,
        weight_decay: float = 1e-2,
        epochs: int = 50,
        learning_rate: float = 1e-3,
        seeds: int = 1,
        seed: int = DEFAULT_SEED,
    ):
        self.hidden = hidden
        self.dropout = dropout
        self.input_dropout = input_dropout
        self.weight_decay = weight_decay
        self.epochs = epochs
        self.learning_rate = learning_rate
        self.seeds = seeds
        self.seed = seed

    def _network(self, inputs: int, outputs: int) -> torch.nn.Module:
        return torch.nn.Sequential(
            torch.nn.Dropout(self.input_dropout),
            torch.nn.Linear(inputs, self.hidden),
            torch.nn.GELU(),
            torch.nn.Dropout(self.dropout),
            torch.nn.Linear(self.hidden, outputs),
        )

    def fit(self, vectors, diagnosis):
        self.scaler_ = StandardScaler().fit(vectors)
        self.classes_ = np.unique(diagnosis)
        x = torch.tensor(self.scaler_.transform(vectors), dtype=torch.float32)
        y = torch.tensor(np.searchsorted(self.classes_, diagnosis))
        weights = torch.tensor(class_balance_weights(diagnosis, self.classes_), dtype=torch.float32)
        loss_function = torch.nn.CrossEntropyLoss(weight=weights)
        self.networks_ = []
        for offset in range(self.seeds):
            generator = torch.Generator().manual_seed(self.seed + offset)
            torch.manual_seed(self.seed + offset)
            network = self._network(x.shape[1], len(self.classes_))
            optimiser = torch.optim.AdamW(
                network.parameters(), lr=self.learning_rate, weight_decay=self.weight_decay
            )
            network.train()
            for _ in range(self.epochs):
                order = torch.randperm(len(x), generator=generator)
                for start in range(0, len(x), 256):
                    batch = order[start : start + 256]
                    optimiser.zero_grad()
                    loss_function(network(x[batch]), y[batch]).backward()
                    optimiser.step()
            self.networks_.append(network.eval())
        return self

    def predict_proba(self, vectors):
        x = torch.tensor(self.scaler_.transform(vectors), dtype=torch.float32)
        with torch.inference_mode():
            outputs = [torch.softmax(network(x), dim=1).numpy() for network in self.networks_]
        return np.mean(outputs, axis=0)

    def predict(self, vectors):
        return self.classes_[self.predict_proba(vectors).argmax(axis=1)]

    def learned_numbers(self) -> int:
        return int(sum(p.numel() for p in self.networks_[0].parameters()))


class CosineKNN(ClassifierMixin, BaseEstimator):
    """The ``k`` most similar training images vote, each with weight ``exp(similarity / T)``.

    As in the kNN evaluation of DINO (Caron et al., 2021). Votes are divided by
    the class frequency in training, so the nevi do not win only by number.
    """

    def __init__(self, k: int = 20, temperature: float = 0.07):
        self.k = k
        self.temperature = temperature

    def fit(self, vectors, diagnosis):
        self.space_ = _CosineSpace().fit(vectors)
        self.memory_ = self.space_.transform(vectors).astype(np.float32)
        self.classes_ = np.unique(diagnosis)
        self.labels_ = np.searchsorted(self.classes_, diagnosis)
        self.class_weights_ = class_balance_weights(diagnosis, self.classes_)
        return self

    def predict_proba(self, vectors):
        queries = self.space_.transform(vectors).astype(np.float32)
        similarity = queries @ self.memory_.T
        k = min(self.k, similarity.shape[1])
        nearest = np.argpartition(-similarity, k - 1, axis=1)[:, :k]
        rows = np.arange(len(queries))[:, None]
        votes = np.exp(similarity[rows, nearest] / self.temperature)
        totals = np.zeros((len(queries), len(self.classes_)))
        np.add.at(totals, (np.repeat(rows, k, axis=1), self.labels_[nearest]), votes)
        return _normalise_rows(totals * self.class_weights_)

    def predict(self, vectors):
        return self.classes_[self.predict_proba(vectors).argmax(axis=1)]

    def learned_numbers(self) -> int:
        return 0  # nothing is learned: the training vectors are kept in memory


class CosinePrototypes(ClassifierMixin, BaseEstimator):
    """One mean direction per class; probability = softmax(similarity / T)."""

    def __init__(self, temperature: float = 0.05):
        self.temperature = temperature

    def fit(self, vectors, diagnosis):
        self.space_ = _CosineSpace().fit(vectors)
        unit = self.space_.transform(vectors)
        self.classes_ = np.unique(diagnosis)
        means = np.stack([unit[diagnosis == c].mean(axis=0) for c in self.classes_])
        self.prototypes_ = means / np.linalg.norm(means, axis=1, keepdims=True)
        return self

    def predict_proba(self, vectors):
        similarity = self.space_.transform(vectors) @ self.prototypes_.T
        return _softmax(similarity / self.temperature)

    def predict(self, vectors):
        return self.classes_[self.predict_proba(vectors).argmax(axis=1)]

    def learned_numbers(self) -> int:
        return int(self.prototypes_.size)


def _logistic(C: float):
    return make_pipeline(
        StandardScaler(),
        LogisticRegression(C=C, class_weight="balanced", max_iter=MAX_ITERATIONS),
    )


class SVMHead(ClassifierMixin, BaseEstimator):
    """Standardise + SVM with RBF kernel, balanced classes, Platt probabilities.

    ``gamma = gamma_scale / number of features``: 1.0 is scikit-learn's "scale"
    on standardised data.
    """

    def __init__(self, C: float = 1.0, gamma_scale: float = 1.0, seed: int = DEFAULT_SEED):
        self.C = C
        self.gamma_scale = gamma_scale
        self.seed = seed

    def fit(self, vectors, diagnosis):
        self.model_ = make_pipeline(
            StandardScaler(),
            SVC(
                C=self.C,
                kernel="rbf",
                gamma=self.gamma_scale / vectors.shape[1],
                class_weight="balanced",
                probability=True,
                random_state=self.seed,
            ),
        ).fit(vectors, diagnosis)
        self.classes_ = self.model_.classes_
        return self

    def predict_proba(self, vectors):
        return self.model_.predict_proba(vectors)

    def predict(self, vectors):
        return self.model_.predict(vectors)

    def learned_numbers(self) -> int:
        svc = self.model_[-1]
        return int(svc.dual_coef_.size + svc.intercept_.size)


def _boosting(learning_rate: float, max_depth: int | None, max_iter: int, seed=DEFAULT_SEED):
    return HistGradientBoostingClassifier(
        learning_rate=learning_rate,
        max_depth=max_depth,
        max_iter=max_iter,
        l2_regularization=1.0,
        class_weight="balanced",
        early_stopping=False,
        random_state=seed,
    )


class TokenSet:
    """The tokens of many images (images x tokens x size), kept once in memory.

    Selecting images (``tokens[rows]``, with positions or a true/false mask)
    gives another ``TokenSet`` that points to the same memory, so the folds of
    the cross-validation cost no copies. The tokens sit on the GPU when there is
    one (Apple ``mps`` or CUDA), in float16, and become float32 one batch at a time.
    """

    def __init__(self, tokens: torch.Tensor, rows: np.ndarray | None = None):
        self.tokens = tokens
        self.rows = np.arange(len(tokens)) if rows is None else np.asarray(rows)

    @classmethod
    def from_array(cls, array: np.ndarray, device: torch.device | str = "auto") -> TokenSet:
        """Copy an array (also a file opened with ``mmap``) to the device in pieces."""
        if isinstance(device, str):
            device = devices.select_device(device)
        tokens = torch.empty(array.shape, dtype=torch.float16, device=device)
        for start in range(0, len(array), 512):
            piece = np.array(array[start : start + 512], dtype=np.float16)  # a writable copy
            tokens[start : start + len(piece)] = torch.from_numpy(piece).to(device)
        return cls(tokens)

    def __len__(self) -> int:
        return len(self.rows)

    @property
    def shape(self) -> tuple[int, ...]:
        return (len(self.rows), *self.tokens.shape[1:])

    @property
    def device(self) -> torch.device:
        return self.tokens.device

    def __getitem__(self, index) -> TokenSet:
        index = np.asarray(index)
        if index.dtype == bool:
            index = np.flatnonzero(index)
        return TokenSet(self.tokens, self.rows[index])

    def batch(self, positions: np.ndarray) -> torch.Tensor:
        """Images at these positions (of this set), as float32 on the device."""
        rows = torch.as_tensor(self.rows[positions], device=self.device)
        return self.tokens.index_select(0, rows).float()


class _EfficientProbe(torch.nn.Module):
    """Multi-query cross-attention of Efficient Probing (Psomas et al., ICLR 2026).

    ``M`` learned query vectors live in the same space as the tokens. Query
    ``j`` gives each token the weight ``softmax over tokens of (token . u_j)``,
    so it chooses where to look; the weighted mean of the tokens is projected
    by its own block of the value matrix ``W_V``. The ``M`` blocks side by side
    form one image vector, read by a linear classifier. There are no key or
    query projections: this is what makes the probe light.

    ``shrink`` makes the image vector smaller than the tokens (size / shrink),
    as in the lightest variant of the paper: fewer numbers to learn.
    """

    def __init__(self, size: int, queries: int, classes: int, dropout: float, shrink: int = 1):
        super().__init__()
        output = size // shrink
        if output % queries:
            raise ValueError(f"The image vector ({output}) must be divisible by {queries} queries.")
        self.queries = torch.nn.Parameter(torch.randn(queries, size) / size**0.5)
        self.values = torch.nn.Linear(size, output)
        self.dropout = torch.nn.Dropout(dropout)
        self.classifier = torch.nn.Linear(output, classes)

    def attention(self, tokens: torch.Tensor) -> torch.Tensor:
        """Weights of each query over the tokens: images x queries x tokens, rows sum to 1."""
        return (tokens @ self.queries.T).softmax(dim=1).transpose(1, 2)

    def forward(self, tokens: torch.Tensor) -> torch.Tensor:
        images, _, size = tokens.shape
        queries = len(self.queries)
        pooled = self.attention(tokens) @ tokens  # images x queries x size
        output = self.values.out_features
        blocks = self.values.weight.view(queries, output // queries, size)
        vector = torch.einsum("bmd,mkd->bmk", pooled, blocks).reshape(images, output)
        return self.classifier(self.dropout(vector + self.values.bias))


class AttentiveProbe(ClassifierMixin, BaseEstimator):
    """Attentive probe on all the tokens of an image (package P4d, level 3).

    Each token channel is first standardised with the mean and spread of the
    training tokens. Training: AdamW, cosine learning rate, class-weighted
    cross-entropy, mini-batches of 256, on the device of the tokens.
    ``seeds`` probes are trained from different starting points and their
    probabilities are averaged.
    Input: a ``TokenSet`` (or an array images x tokens x size, for tests).
    """

    def __init__(
        self,
        queries: int = 16,
        dropout: float = 0.3,
        weight_decay: float = 0.1,
        epochs: int = 20,
        learning_rate: float = 3e-4,
        batch_size: int = 256,
        shrink: int = 1,
        seeds: int = 1,
        seed: int = DEFAULT_SEED,
    ):
        self.shrink = shrink
        self.seeds = seeds
        self.queries = queries
        self.dropout = dropout
        self.weight_decay = weight_decay
        self.epochs = epochs
        self.learning_rate = learning_rate
        self.batch_size = batch_size
        self.seed = seed

    @staticmethod
    def _as_tokens(tokens) -> TokenSet:
        if isinstance(tokens, TokenSet):
            return tokens
        return TokenSet(torch.as_tensor(np.asarray(tokens), dtype=torch.float16))

    def _standardise(self, x: torch.Tensor) -> torch.Tensor:
        return (x - self.mean_) / self.scale_

    def fit(self, tokens, diagnosis):
        tokens = self._as_tokens(tokens)
        device = tokens.device
        self.classes_ = np.unique(diagnosis)
        generator = np.random.default_rng(self.seed)
        sample = np.sort(generator.choice(len(tokens), min(len(tokens), 500), replace=False))
        x = tokens.batch(sample)
        self.mean_ = x.mean(dim=(0, 1))
        self.scale_ = x.std(dim=(0, 1)).clamp_min(1e-6)
        del x
        y = torch.as_tensor(np.searchsorted(self.classes_, diagnosis), device=device)
        weights = class_balance_weights(diagnosis, self.classes_)
        loss_function = torch.nn.CrossEntropyLoss(
            weight=torch.tensor(weights, dtype=torch.float32, device=device)
        )
        self.networks_ = []
        for offset in range(self.seeds):
            if offset:
                generator = np.random.default_rng(self.seed + offset)
            torch.manual_seed(self.seed + offset)
            network = _EfficientProbe(
                tokens.shape[2], self.queries, len(self.classes_), self.dropout, self.shrink
            ).to(device)
            optimiser = torch.optim.AdamW(
                network.parameters(), lr=self.learning_rate, weight_decay=self.weight_decay
            )
            steps = self.epochs * -(-len(tokens) // self.batch_size)
            schedule = torch.optim.lr_scheduler.CosineAnnealingLR(optimiser, max(steps, 1))
            network.train()
            for _ in range(self.epochs):
                order = generator.permutation(len(tokens))
                for start in range(0, len(tokens), self.batch_size):
                    batch = order[start : start + self.batch_size]
                    optimiser.zero_grad()
                    scores = network(self._standardise(tokens.batch(batch)))
                    loss_function(scores, y[torch.as_tensor(batch, device=device)]).backward()
                    optimiser.step()
                    schedule.step()
            self.networks_.append(network.eval())
        self.network_ = self.networks_[0]  # its attention maps are the ones shown
        return self

    def _scores(self, tokens, what: str) -> np.ndarray:
        tokens = self._as_tokens(tokens)
        outputs = []
        with torch.inference_mode():
            for start in range(0, len(tokens), self.batch_size):
                positions = np.arange(start, min(start + self.batch_size, len(tokens)))
                x = self._standardise(tokens.batch(positions))
                if what == "attention":
                    outputs.append(self.network_.attention(x).cpu().numpy())
                else:
                    shares = [torch.softmax(n(x), dim=1) for n in self.networks_]
                    outputs.append(torch.stack(shares).mean(dim=0).cpu().numpy())
        return np.concatenate(outputs)

    def predict_proba(self, tokens):
        return self._scores(tokens, "probabilities")

    def attention(self, tokens) -> np.ndarray:
        """Where each query looks: images x queries x tokens (for the maps of M4)."""
        return self._scores(tokens, "attention")

    def predict(self, tokens):
        return self.classes_[self.predict_proba(tokens).argmax(axis=1)]

    def learned_numbers(self) -> int:
        return int(sum(p.numel() for p in self.network_.parameters()))


TABPFN_MAX_FEATURES = 2000  # the largest table TabPFN-2.5 was built and tested for


def tabpfn_weights() -> Path:
    """Where ``neo-data download tabpfn_2_5 --yes`` puts the classifier checkpoint."""
    from neo import paths
    from neo.data.sources import get_source

    source = get_source("tabpfn_2_5")
    return paths.subdir(source.folder) / source.key / source.files[0].name


class TabPFNHead(ClassifierMixin, BaseEstimator):
    """TabPFN-2.5 (Prior Labs, arXiv 2511.08667) used as a head.

    It is not trained on our images: the training vectors and diagnoses are
    given to a pre-trained transformer as context, and it predicts the new
    rows in one pass ("in-context learning"). ``balance_probabilities``
    rescales the probabilities to the class frequencies, which suits the
    balanced metrics. Licence: research only, no commercial or production use.
    The checkpoint is the one downloaded and verified by ``neo-data download``,
    so nothing is fetched from the internet at run time.
    """

    def __init__(
        self,
        n_estimators: int = 4,
        balance_probabilities: bool = True,
        device: str = "auto",
        seed: int = DEFAULT_SEED,
    ):
        self.n_estimators = n_estimators
        self.balance_probabilities = balance_probabilities
        self.device = device
        self.seed = seed

    def fit(self, vectors, diagnosis):
        from tabpfn import TabPFNClassifier

        if vectors.shape[1] > TABPFN_MAX_FEATURES:
            raise ValueError(
                f"TabPFN-2.5 reads at most {TABPFN_MAX_FEATURES} numbers per row, "
                f"these vectors have {vectors.shape[1]}."
            )
        weights = tabpfn_weights()
        if not weights.is_file():
            raise FileNotFoundError(f"{weights} missing: run 'neo-data download tabpfn_2_5 --yes'.")
        self.classes_ = np.unique(diagnosis)
        device = str(devices.select_device(self.device))
        self.model_ = TabPFNClassifier(
            model_path=str(weights),
            n_estimators=self.n_estimators,
            balance_probabilities=self.balance_probabilities,
            device=device,
            random_state=self.seed,
            ignore_pretraining_limits=True,  # 7,000 rows of 1,024 numbers are within the limits
        ).fit(np.asarray(vectors, dtype=np.float32), np.searchsorted(self.classes_, diagnosis))
        return self

    def predict_proba(self, vectors):
        probabilities = self.model_.predict_proba(np.asarray(vectors, dtype=np.float32))
        return _normalise_rows(probabilities)

    def predict(self, vectors):
        return self.classes_[self.predict_proba(vectors).argmax(axis=1)]

    def learned_numbers(self) -> int:
        return 0  # nothing is learned on our images: the model reads them as context


@dataclass(frozen=True)
class Probe:
    """One head and the settings tried for it."""

    name: str
    description: str
    build: object  # callable(**settings) -> classifier
    grid: dict[str, tuple] = field(default_factory=dict)
    parallel_folds: bool = False  # fit the folds at the same time (single-threaded heads)

    def settings(self) -> list[dict]:
        names = list(self.grid)
        combinations = [
            dict(zip(names, values, strict=True))
            for values in itertools.product(*self.grid.values())
        ]
        if len(combinations) > MAX_SETTINGS:
            raise ValueError(f"{self.name}: {len(combinations)} settings, budget is {MAX_SETTINGS}")
        return combinations or [{}]


PROBES: dict[str, Probe] = {
    p.name: p
    for p in (
        Probe(
            "logistic",
            "standardise + logistic regression, balanced classes",
            _logistic,
            {"C": DEFAULT_CS},
        ),
        Probe(
            "logistic_la",
            "logistic regression + logit adjustment",
            LogitAdjustedLogistic,
            {"C": DEFAULT_CS, "tau": (0.5, 1.0, 1.5)},
        ),
        Probe(
            "mlp",
            "one hidden layer (GELU, dropout), class-weighted, 3 seeds averaged",
            MLPHead,
            # Dropout 0.5 and weight decay 0.1 are fixed: a first scan on two folds
            # showed that weaker regularisation over-fits within a few epochs.
            # Widened after the first run, where 2048 units and 1e-4 always won.
            {
                "hidden": (2048, 4096),
                "input_dropout": (0.2, 0.5),
                "epochs": (15, 30),
                "learning_rate": (3e-5, 1e-4, 3e-4),
                "dropout": (0.5,),
                "weight_decay": (0.1,),
            },
        ),
        Probe(
            "knn",
            "k nearest neighbours, cosine, weighted votes, balanced classes",
            CosineKNN,
            {"k": (20, 50, 100, 200, 500, 1000), "temperature": (0.03, 0.07, 0.2)},
        ),
        Probe(
            "prototypes",
            "one mean vector per class, cosine",
            CosinePrototypes,
            {"temperature": (0.1, 0.2, 0.5, 1.0, 2.0, 5.0)},
        ),
        Probe(
            "svm_rbf",
            "standardise + SVM with RBF kernel, balanced classes",
            SVMHead,
            {"C": (3.0, 10.0, 30.0, 100.0), "gamma_scale": (0.125, 0.25, 0.5, 1.0)},
            parallel_folds=True,
        ),
        Probe(
            "boosting",
            "gradient boosting of trees, balanced classes",
            _boosting,
            # Smaller grid: one fit takes about a minute on 1,024 numbers per image.
            # Widened downwards after the first run, where the smallest trees won.
            {"learning_rate": (0.1,), "max_depth": (2, 3, 4), "max_iter": (50, 100, 200)},
        ),
        Probe(
            "attentive",
            "Efficient Probing: learned queries choose the tokens, then a linear layer",
            AttentiveProbe,
            # Dropout and weight decay fixed, as for the MLP; the paper finds that
            # the probe converges within about 10 epochs.
            {
                "queries": (4, 16, 64),
                "learning_rate": (1e-4, 3e-4, 1e-3),
                "epochs": (10, 30),
                "dropout": (0.3,),
                "weight_decay": (0.1,),
            },
        ),
        Probe(
            "attentive_reg",
            "attentive probe, second round: smaller image vector, more dropout, 3 seeds",
            AttentiveProbe,
            # After the first round: the number of queries mattered little, and
            # the probe over-fitted when it trained too long (1.1 million numbers
            # on 7,000 images). Here the training length is scanned at the best
            # learning rate, with fewer numbers (shrink 8) and more dropout.
            {
                "queries": (16,),
                "shrink": (1, 8),
                "dropout": (0.3, 0.6),
                "epochs": (15, 30, 60),
                "learning_rate": (1e-4,),
                "weight_decay": (0.1,),
            },
        ),
    )
}
PROBES["tabpfn"] = Probe(
    "tabpfn",
    "TabPFN-2.5, in-context learning, no training on our images",
    TabPFNHead,
    # Only two settings: one fold takes about 10 minutes on the Mac GPU.
    {"balance_probabilities": (True, False), "n_estimators": (4,)},
)
# Heads that read all the tokens (a TokenSet) instead of one vector per image.
TOKEN_HEADS = {"attentive", "attentive_reg"}
# Settings used only for the final model, not during the search (to keep it affordable).
FINAL_EXTRAS = {"mlp": {"seeds": 3}, "attentive_reg": {"seeds": 3}}


def get_probe(name: str) -> Probe:
    if name not in PROBES:
        raise ValueError(f"Unknown head '{name}'. Available: {sorted(PROBES)}")
    return PROBES[name]


def learned_numbers(model) -> int:
    """How many numbers the head learned (for kNN: none, it keeps the training vectors)."""
    if hasattr(model, "learned_numbers"):
        return model.learned_numbers()
    if hasattr(model, "_predictors"):  # gradient boosting: count the tree nodes
        return int(sum(tree.nodes.size for trees in model._predictors for tree in trees))
    last = model[-1]
    return int(last.coef_.size + last.intercept_.size)


@dataclass
class TunedProbe:
    """A head trained on all the training images, and how its settings were chosen."""

    name: str
    model: object
    classes: list[str]
    best: dict
    search: pd.DataFrame  # one row per setting: mean and spread of the fold losses
    fit_seconds: float
    learned: int

    @property
    def at_edge(self) -> list[str]:
        """Numeric settings whose best value is the smallest or largest tried.

        Only settings with at least three values count: with two, every choice
        is at an edge and the warning would say nothing.
        """
        probe = PROBES[self.name]
        return [
            key
            for key, values in probe.grid.items()
            if len(values) > 2
            and all(isinstance(v, int | float) for v in values)
            and self.best[key] in (min(values), max(values))
        ]

    def predict_proba(self, vectors: np.ndarray) -> np.ndarray:
        return self.model.predict_proba(vectors)


def tune(
    name: str,
    vectors: np.ndarray,
    diagnosis: np.ndarray,
    lesions: np.ndarray,
    folds: int = DEFAULT_FOLDS,
    seed: int = DEFAULT_SEED,
    progress: Callable[[int, int, int, int], None] | None = None,
) -> TunedProbe:
    """Choose the settings of one head by cross-validation by lesion, then train on everything.

    ``progress(setting, settings, fold, folds)`` is called after each fold of each
    setting tried (for a progress line); heads that fit their folds in parallel
    report once per setting, with ``fold == folds``.
    """
    probe = get_probe(name)
    splitter = StratifiedGroupKFold(n_splits=folds, shuffle=True, random_state=seed)
    fold_rows = list(splitter.split(vectors, diagnosis, groups=lesions))

    def fold_loss(settings: dict, train: np.ndarray, held_out: np.ndarray) -> float:
        model = probe.build(**settings).fit(vectors[train], diagnosis[train])
        probabilities = model.predict_proba(vectors[held_out])
        return balanced_log_loss(diagnosis[held_out], probabilities, model.classes_)

    rows = []
    grid = probe.settings()
    for number, settings in enumerate(grid, start=1):
        if probe.parallel_folds:
            losses = Parallel(n_jobs=folds)(
                delayed(fold_loss)(settings, train, held_out) for train, held_out in fold_rows
            )
            if progress is not None:
                progress(number, len(grid), folds, folds)
        else:
            losses = []
            for fold, (train, held_out) in enumerate(fold_rows, start=1):
                losses.append(fold_loss(settings, train, held_out))
                if progress is not None:
                    progress(number, len(grid), fold, folds)
        rows.append({**settings, "balanced_log_loss": np.mean(losses), "std": np.std(losses)})
    search = pd.DataFrame(rows)
    best_row = search.loc[search["balanced_log_loss"].idxmin()]
    best = {key: _plain(best_row[key]) for key in probe.grid}
    start = time.perf_counter()
    model = probe.build(**best, **FINAL_EXTRAS.get(name, {})).fit(vectors, diagnosis)
    seconds = time.perf_counter() - start
    return TunedProbe(
        name,
        model,
        [str(c) for c in model.classes_],
        best,
        search,
        seconds,
        learned_numbers(model),
    )


def _plain(value):
    """Turn numpy scalars and NaN (``max_depth=None`` in a table) back into plain values."""
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return None
    if isinstance(value, np.bool_):  # a yes/no setting, e.g. TabPFN's balance_probabilities
        return bool(value)
    if isinstance(value, np.integer):
        return int(value)
    if isinstance(value, np.floating):
        return int(value) if float(value).is_integer() and abs(value) >= 1 else float(value)
    return value
