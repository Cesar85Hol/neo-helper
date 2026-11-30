"""Baselines of package P4: frozen backbone + linear head, measured on validation.

    neo-baseline ham10000                      # every backbone, 1000 bootstrap rounds
    neo-baseline ham10000 --backbones resnet50_in1k --bootstrap 200

For each backbone:

1. read the saved image vectors (``neo-data embed``) and the split by lesion;
2. train the linear head on the training part (``neo/heads.py``);
3. measure it on the validation part (``neo/metrics.py``), overall and in
   subgroups: each centre, images with and without a dark border, and only
   the images whose diagnosis was confirmed by histology;
4. record everything in MLflow (``~/neo-helper-data/mlruns``) and write a
   summary table in ``ml/results/``.

The test part is never read here: it is kept for the single final measurement.
"""

from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

from neo import backbones, heads, metrics, paths
from neo.data import artifacts, registry, split

RESULTS_DIR = Path(__file__).resolve().parents[1] / "results"
EXPERIMENT = "p4-linear-heads"


def tracking_uri() -> str:
    """MLflow keeps its runs in a SQLite file inside the data folder."""
    folder = paths.subdir("mlruns", create=True)
    return f"sqlite:///{folder / 'mlflow.db'}"


def load_parts(source: str) -> pd.DataFrame:
    """Registry rows of the training and validation parts, with split and dark-border flag.

    Rows keep the registry order, which is the order of the saved vectors.
    """
    frame = registry.load(source)
    parts = split.load(source)[["uid", "split"]]
    frame = frame.merge(parts, on="uid", how="left", validate="one_to_one")
    scores_file = paths.subdir("registry") / f"{source}_artifact_scores.csv"
    if scores_file.is_file():
        scores = pd.read_csv(scores_file, usecols=["uid", "dark_corners_pixels"])
        frame = frame.merge(scores, on="uid", how="left", validate="one_to_one")
        frame["dark_border"] = frame["dark_corners_pixels"] > artifacts.DEFAULT_THRESHOLD
    return frame


def subgroups(frame: pd.DataFrame) -> dict[str, np.ndarray]:
    """Boolean masks of the subgroups reported next to the overall result."""
    groups = {"all": np.ones(len(frame), dtype=bool)}
    for centre in sorted(frame["centre"].dropna().unique()):
        groups[f"centre={centre}"] = (frame["centre"] == centre).to_numpy()
    if "dark_border" in frame:
        groups["dark_border=yes"] = frame["dark_border"].to_numpy(dtype=bool)
        groups["dark_border=no"] = ~frame["dark_border"].to_numpy(dtype=bool)
    groups["histology_only"] = (frame["label_source"] == "histology").to_numpy()
    return groups


def run_one(
    key: str,
    frame: pd.DataFrame,
    source: str,
    rounds: int = metrics.DEFAULT_BOOTSTRAP,
) -> dict:
    """Train and measure one baseline. ``frame`` is the full registry with a ``split`` column."""
    vectors = backbones.cached_vectors(key, frame.drop(columns=["split"]), source)
    train = (frame["split"] == "train").to_numpy()
    valid = (frame["split"] == "val").to_numpy()
    if not train.any() or not valid.any():
        raise ValueError("The split has no training or no validation images: check its part names.")
    head = heads.fit(
        vectors[train],
        frame.loc[train, "diagnosis"].to_numpy(),
        frame.loc[train, "lesion_id"].to_numpy(),
    )
    seen = frame.loc[valid].reset_index(drop=True)
    probabilities = head.predict_proba(vectors[valid])
    results = {}
    for name, mask in subgroups(seen).items():
        if mask.sum() == 0:
            continue
        part = seen[mask]
        results[name] = {
            "images": int(mask.sum()),
            "malignant": int(part["malignant"].sum()),
            "metrics": metrics.evaluate(
                part["diagnosis"].to_numpy(),
                probabilities[mask],
                head.classes,
                part["lesion_id"].to_numpy(),
                rounds=rounds,
            ),
        }
    predictions = pd.DataFrame(probabilities, columns=[f"p_{c}" for c in head.classes])
    predictions.insert(0, "uid", seen["uid"])
    predictions["malignancy_score"] = metrics.malignancy_score(probabilities, head.classes)
    return {
        "backbone": key,
        "vector_size": int(vectors.shape[1]),
        "trained_parameters": head.trained_parameters,
        "best_c": head.best_c,
        "c_at_edge": head.c_at_edge,
        "cross_validation": head.cross_validation,
        "results": results,
        "predictions": predictions,
    }


def summary_rows(outcome: dict) -> list[dict]:
    """One flat row per subgroup and metric, for the results table."""
    rows = []
    for group, result in outcome["results"].items():
        for metric, value in result["metrics"].items():
            rows.append(
                {
                    "backbone": outcome["backbone"],
                    "subgroup": group,
                    "images": result["images"],
                    "malignant": result["malignant"],
                    "metric": metric,
                    **value,
                }
            )
    return rows


def log_to_mlflow(outcome: dict, source: str, rounds: int) -> str:
    """Record one baseline as an MLflow run; returns the run id."""
    import mlflow

    mlflow.set_tracking_uri(tracking_uri())
    if mlflow.get_experiment_by_name(EXPERIMENT) is None:
        # Files of the runs go next to the database, not into the current folder.
        store = paths.subdir("mlruns", create=True) / "artifacts"
        mlflow.create_experiment(EXPERIMENT, artifact_location=store.as_uri())
    mlflow.set_experiment(EXPERIMENT)
    with mlflow.start_run(run_name=f"{outcome['backbone']}-linear") as run:
        mlflow.log_params(
            {
                "backbone": outcome["backbone"],
                "dataset": source,
                "split": "lesion_v1",
                "head": "standardise + logistic regression, balanced classes",
                "C": outcome["best_c"],
                "vector_size": outcome["vector_size"],
                "trained_parameters": outcome["trained_parameters"],
                "bootstrap_rounds": rounds,
            }
        )
        for name, value in outcome["results"]["all"]["metrics"].items():
            mlflow.log_metric(f"val_{name}", value["value"])
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            outcome["predictions"].to_csv(folder / "validation_predictions.csv", index=False)
            outcome["cross_validation"].to_csv(folder / "choice_of_C.csv", index=False)
            pd.DataFrame(summary_rows(outcome)).to_csv(folder / "metrics.csv", index=False)
            (folder / "results.json").write_text(json.dumps(outcome["results"], indent=2))
            mlflow.log_artifacts(str(folder))
        return run.info.run_id


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="neo-baseline", description=__doc__.splitlines()[0])
    parser.add_argument("dataset", choices=["ham10000"])
    parser.add_argument("--backbones", help="Comma-separated backbone keys (default: all).")
    parser.add_argument("--bootstrap", type=int, default=metrics.DEFAULT_BOOTSTRAP)
    parser.add_argument("--no-mlflow", action="store_true", help="Do not record the runs.")
    args = parser.parse_args(argv)

    keys = args.backbones.split(",") if args.backbones else sorted(backbones.BACKBONES)
    for key in keys:
        backbones.get_backbone(key)  # fail early on a wrong name
    frame = load_parts(args.dataset)
    print(
        f"Images: {int((frame['split'] == 'train').sum())} train, "
        f"{int((frame['split'] == 'val').sum())} validation (test not used)"
    )
    rows = []
    for key in keys:
        print(f"{key}: choosing C by cross-validation, training the head, measuring...")
        outcome = run_one(key, frame, args.dataset, args.bootstrap)
        overall = outcome["results"]["all"]["metrics"]
        print(f"  C = {outcome['best_c']}, {outcome['trained_parameters']} trained weights")
        if outcome["c_at_edge"]:
            print("  WARNING: the best C is at the edge of the values tried; widen the range.")
        for name in ("balanced_accuracy", "malignant_auc", "specificity_at_sensitivity_95"):
            m = overall[name]
            print(f"  {name}: {m['value']:.3f} [{m['low']:.3f}, {m['high']:.3f}]")
        if not args.no_mlflow:
            print(f"  MLflow run: {log_to_mlflow(outcome, args.dataset, args.bootstrap)}")
        rows.extend(summary_rows(outcome))
    RESULTS_DIR.mkdir(exist_ok=True)
    table = RESULTS_DIR / f"baselines_{args.dataset}_validation.csv"
    new = pd.DataFrame(rows).round(4)
    if table.is_file():  # keep the rows of the backbones that were not run this time
        old = pd.read_csv(table)
        new = pd.concat([old[~old["backbone"].isin(keys)], new], ignore_index=True)
    new.sort_values(["backbone"], kind="stable").to_csv(table, index=False)
    print(f"Summary table: {table}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
