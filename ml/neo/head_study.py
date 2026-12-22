"""Package P4d, level 1: several heads on the same frozen vectors, measured on validation.

    neo-heads ham10000                                   # every backbone and head
    neo-heads ham10000 --backbones panderm_large --heads logistic,mlp,knn
    neo-heads ham10000 --compare-only                    # only redo the paired comparisons
    neo-heads ham10000 --features clsmean --backbones panderm_large   # level 2
    neo-heads ham10000 --features tokens --backbones panderm_large    # level 3

What the head reads (``--features``):

- ``cls`` (level 1): the class token, the same vector as the baselines;
- ``clsmean`` (level 2): class token and mean of the patch tokens side by side,
  as in the linear evaluation of DINOv2 (``neo-data tokens``). These rows are
  labelled ``<backbone>+clsmean`` in the tables;
- ``tokens`` (level 3): every token of every image, read by the attentive
  head (``attentive``), labelled ``<backbone>+tokens``. The tokens saved by
  ``neo-data tokens --keep-tokens`` are copied once to the GPU.

For each backbone and head:

1. choose the head's settings by cross-validation by lesion inside the
   training part (``neo/probes.py``), then train it on the whole training part;
2. measure it on the validation part, overall and in the same subgroups as
   the baselines (``neo/baseline.py``), with bootstrap intervals by lesion;
3. save its validation probabilities in ``predictions/`` in the data folder
   (they come from licensed images and weights, so they stay out of git).

Then every pair that matters is compared on the *same* images with a paired
bootstrap (``metrics.paired_difference``): each head against the logistic
regression of its backbone, and each backbone against PanDerm with the same head.

Tables go to ``ml/results/``: ``heads_<dataset>_validation.csv`` (metrics),
``heads_<dataset>_settings.csv`` (chosen settings, time, size) and
``heads_<dataset>_paired.csv`` (differences). The test part is never read.
"""

from __future__ import annotations

import argparse
import json
import tempfile
import time
from pathlib import Path

import numpy as np
import pandas as pd

from neo import backbones, metrics, paths, probes
from neo.baseline import RESULTS_DIR, load_parts, subgroups, tracking_uri

EXPERIMENT = "p4d-heads"
REFERENCE_HEAD = "logistic"
REFERENCE_BACKBONE = "panderm_large"
FEATURES = {"cls": "", "clsmean": "+clsmean", "tokens": "+tokens"}  # suffix of the label
# The attentive head on all tokens is compared with these heads on the class
# token alone and on class token + patch mean.
TOKEN_REFERENCES = ("logistic", "logistic_la", "mlp")
PAIRED_SUBGROUPS = ("all", "histology_only")


def predictions_file(source: str, key: str, head: str) -> Path:
    folder = paths.subdir("predictions", create=True) / "p4d"
    folder.mkdir(exist_ok=True)
    return folder / f"{source}_{key}_{head}_validation.csv"


def _progress_line(label: str, head: str, job: int, jobs: int, began: float):
    """Print ``[ 37%] panderm_large + mlp: setting 5/24, fold 2/5, about 12 min left``."""

    def report(setting: int, settings: int, fold: int, folds: int) -> None:
        share = (job + (setting - 1 + fold / folds) / settings) / jobs
        elapsed = time.perf_counter() - began
        left = elapsed / share * (1 - share) if share else 0.0
        print(
            f"  [{100 * share:3.0f}%] {label} + {head}: setting {setting}/{settings}, "
            f"fold {fold}/{folds}, about {left / 60:.0f} min left",
            flush=True,
        )
        if setting == settings and fold == folds:
            print("  training the best setting on all training images...", flush=True)

    return report


def run_one(
    key: str,
    head: str,
    vectors: np.ndarray,
    frame: pd.DataFrame,
    rounds: int = metrics.DEFAULT_BOOTSTRAP,
    progress=None,
) -> dict:
    """Tune, train and measure one head on one backbone's vectors."""
    train = (frame["split"] == "train").to_numpy()
    valid = (frame["split"] == "val").to_numpy()
    if not train.any() or not valid.any():
        raise ValueError("The split has no training or no validation images: check its part names.")
    tuned = probes.tune(
        head,
        vectors[train],
        frame.loc[train, "diagnosis"].to_numpy(),
        frame.loc[train, "lesion_id"].to_numpy(),
        progress=progress,
    )
    seen = frame.loc[valid].reset_index(drop=True)
    start = time.perf_counter()
    probabilities = tuned.predict_proba(vectors[valid])
    predict_seconds = time.perf_counter() - start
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
                tuned.classes,
                part["lesion_id"].to_numpy(),
                rounds=rounds,
            ),
        }
    predictions = pd.DataFrame(probabilities, columns=[f"p_{c}" for c in tuned.classes])
    predictions.insert(0, "uid", seen["uid"])
    return {
        "backbone": key,
        "head": head,
        "tuned": tuned,
        "predict_seconds": predict_seconds,
        "results": results,
        "predictions": predictions,
    }


def metric_rows(outcome: dict) -> list[dict]:
    rows = []
    for group, result in outcome["results"].items():
        for metric, value in result["metrics"].items():
            rows.append(
                {
                    "backbone": outcome["backbone"],
                    "head": outcome["head"],
                    "subgroup": group,
                    "images": result["images"],
                    "malignant": result["malignant"],
                    "metric": metric,
                    **value,
                }
            )
    return rows


def settings_row(outcome: dict) -> dict:
    tuned = outcome["tuned"]
    return {
        "backbone": outcome["backbone"],
        "head": outcome["head"],
        "settings": json.dumps(tuned.best),
        "settings_tried": len(tuned.search),
        "cv_balanced_log_loss": round(float(tuned.search["balanced_log_loss"].min()), 4),
        "at_edge": ",".join(tuned.at_edge),
        "learned_numbers": tuned.learned,
        "fit_seconds": round(tuned.fit_seconds, 2),
        "predict_seconds": round(outcome["predict_seconds"], 3),
    }


def paired_rows(frame: pd.DataFrame, source: str, rounds: int, pairs: list[tuple]) -> list[dict]:
    """Paired differences for the given ((backbone, head), (backbone, head)) pairs."""
    seen = frame[frame["split"] == "val"].reset_index(drop=True)
    groups = subgroups(seen)
    rows = []
    for (key_a, head_a), (key_b, head_b) in pairs:
        file_a, file_b = (
            predictions_file(source, key_a, head_a),
            predictions_file(source, key_b, head_b),
        )
        if not (file_a.is_file() and file_b.is_file()):
            continue
        a, b = pd.read_csv(file_a), pd.read_csv(file_b)
        if a["uid"].tolist() != seen["uid"].tolist() or b["uid"].tolist() != seen["uid"].tolist():
            raise ValueError(f"Saved predictions do not match the validation images: {file_a.name}")
        classes = [c[2:] for c in a.columns if c.startswith("p_")]
        columns = [f"p_{c}" for c in classes]
        for group in PAIRED_SUBGROUPS:
            mask = groups[group]
            part = seen[mask]
            difference = metrics.paired_difference(
                part["diagnosis"].to_numpy(),
                a.loc[mask, columns].to_numpy(),
                b.loc[mask, columns].to_numpy(),
                classes,
                part["lesion_id"].to_numpy(),
                rounds=rounds,
            )
            for metric, value in difference.items():
                rows.append(
                    {
                        "a_backbone": key_a,
                        "a_head": head_a,
                        "b_backbone": key_b,
                        "b_head": head_b,
                        "subgroup": group,
                        "metric": metric,
                        **value,
                    }
                )
    return rows


def pairs_to_compare(keys: list[str], heads: list[str]) -> list[tuple]:
    """The comparisons that matter, among backbone labels such as ``dinov2_vitl14+clsmean``.

    - each head against the logistic regression on the same vectors;
    - each backbone against PanDerm, with the same head and the same features;
    - class token + patch mean against the class token alone (level 2 vs level 1);
    - the attentive head on all tokens against the logistic regression, logit
      adjustment and MLP of levels 1 and 2 (level 3 vs levels 1 and 2).
    """
    pairs = []
    for key in keys:
        for head in heads:
            if head != REFERENCE_HEAD:
                pairs.append(((key, head), (key, REFERENCE_HEAD)))
    for suffix in FEATURES.values():
        reference = REFERENCE_BACKBONE + suffix
        if reference not in keys:
            continue
        for head in heads:
            for key in keys:
                if key != reference and key.endswith(suffix) and (suffix or "+" not in key):
                    pairs.append(((reference, head), (key, head)))
    for key in keys:
        for suffix in FEATURES.values():
            if suffix and key.endswith(suffix) and key[: -len(suffix)] in keys:
                for head in heads:
                    pairs.append(((key, head), (key[: -len(suffix)], head)))
    for key in keys:
        tokens = FEATURES["tokens"]
        if not key.endswith(tokens):
            continue
        base = key[: -len(tokens)]
        for token_head in sorted(probes.TOKEN_HEADS):
            for other in (base, base + FEATURES["clsmean"]):
                if other in keys:
                    for head in TOKEN_REFERENCES:
                        pairs.append(((key, token_head), (other, head)))
        pairs.append(((key, "attentive_reg"), (key, "attentive")))  # second round vs first
    return pairs


def load_token_set(key: str, frame: pd.DataFrame, source: str) -> probes.TokenSet:
    """All tokens of one backbone, checked against the image list and copied to the GPU."""
    files = backbones.tokens_paths(key, source)
    if not files["tokens"].is_file():
        raise FileNotFoundError(
            f"No saved tokens for {key}: run 'neo-data tokens {source} --backbones {key} "
            "--keep-tokens' first."
        )
    if pd.read_csv(files["uids"])["uid"].tolist() != frame["uid"].tolist():
        raise ValueError(f"The saved tokens of {key} do not match the image list.")
    print(f"Copying the tokens of {key} to the GPU...", flush=True)
    return probes.TokenSet.from_array(backbones.load_tokens(key, source))


def log_to_mlflow(outcome: dict, source: str, rounds: int) -> str:
    import mlflow

    mlflow.set_tracking_uri(tracking_uri())
    if mlflow.get_experiment_by_name(EXPERIMENT) is None:
        store = paths.subdir("mlruns", create=True) / "artifacts"
        mlflow.create_experiment(EXPERIMENT, artifact_location=store.as_uri())
    mlflow.set_experiment(EXPERIMENT)
    tuned = outcome["tuned"]
    with mlflow.start_run(run_name=f"{outcome['backbone']}-{outcome['head']}") as run:
        mlflow.log_params(
            {
                "backbone": outcome["backbone"],
                "head": outcome["head"],
                "description": probes.PROBES[outcome["head"]].description,
                "dataset": source,
                "split": "lesion_v1",
                "settings": json.dumps(tuned.best),
                "learned_numbers": tuned.learned,
                "bootstrap_rounds": rounds,
            }
        )
        for name, value in outcome["results"]["all"]["metrics"].items():
            mlflow.log_metric(f"val_{name}", value["value"])
        mlflow.log_metric("fit_seconds", tuned.fit_seconds)
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            tuned.search.to_csv(folder / "settings_search.csv", index=False)
            pd.DataFrame(metric_rows(outcome)).to_csv(folder / "metrics.csv", index=False)
            mlflow.log_artifacts(str(folder))
        return run.info.run_id


def _merge(table: Path, new: pd.DataFrame, done: set[tuple], columns=("backbone", "head")):
    """Replace the rows of the (backbone, head) pairs run now, keep the others."""
    if table.is_file():
        old = pd.read_csv(table)
        keep = [tuple(row) not in done for row in old[list(columns)].itertuples(index=False)]
        new = pd.concat([old[keep], new], ignore_index=True)
    new.sort_values(list(columns), kind="stable").to_csv(table, index=False)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="neo-heads", description=__doc__.splitlines()[0])
    parser.add_argument("dataset", choices=["ham10000"])
    parser.add_argument("--backbones", help="Comma-separated backbone keys (default: all).")
    parser.add_argument(
        "--heads", help=f"Comma-separated heads (default: {','.join(probes.PROBES)})."
    )
    parser.add_argument(
        "--features", choices=sorted(FEATURES), default="cls", help="What the head reads."
    )
    parser.add_argument("--bootstrap", type=int, default=metrics.DEFAULT_BOOTSTRAP)
    parser.add_argument(
        "--compare-only", action="store_true", help="Only redo the paired comparisons."
    )
    parser.add_argument("--no-mlflow", action="store_true", help="Do not record the runs.")
    args = parser.parse_args(argv)

    keys = args.backbones.split(",") if args.backbones else sorted(backbones.BACKBONES)
    reads_tokens = args.features == "tokens"
    default_heads = [h for h in probes.PROBES if (h in probes.TOKEN_HEADS) == reads_tokens]
    heads = args.heads.split(",") if args.heads else default_heads
    for key in keys:
        backbones.get_backbone(key)  # fail early on a wrong name
    for head in heads:
        probes.get_probe(head)
        if (head in probes.TOKEN_HEADS) != reads_tokens:
            parser.error(f"Head '{head}' does not read '--features {args.features}'.")
    frame = load_parts(args.dataset)
    RESULTS_DIR.mkdir(exist_ok=True)

    if not args.compare_only:
        print(
            f"Images: {int((frame['split'] == 'train').sum())} train, "
            f"{int((frame['split'] == 'val').sum())} validation (test not used)"
        )
        metric_table, settings_table, done = [], [], set()
        jobs, began = len(keys) * len(heads), time.perf_counter()
        for number, key in enumerate(keys):
            images = frame.drop(columns=["split"])
            if args.features == "cls":
                vectors = backbones.cached_vectors(key, images, args.dataset)
            elif args.features == "clsmean":
                vectors = backbones.cached_tokens(key, images, args.dataset, progress=True)
            else:
                vectors = load_token_set(key, images, args.dataset)
            label = key + FEATURES[args.features]
            for offset, head in enumerate(heads):
                job = number * len(heads) + offset
                print(f"{label} + {head}: choosing settings, training, measuring...", flush=True)
                reporter = _progress_line(label, head, job, jobs, began)
                outcome = run_one(label, head, vectors, frame, args.bootstrap, reporter)
                outcome["predictions"].to_csv(
                    predictions_file(args.dataset, label, head), index=False
                )
                row = settings_row(outcome)
                overall = outcome["results"]["all"]["metrics"]
                print(
                    f"  settings {row['settings']}, {row['learned_numbers']} learned numbers, "
                    f"fit {row['fit_seconds']} s"
                )
                if row["at_edge"]:
                    print(f"  WARNING: best value at the edge of the grid for: {row['at_edge']}")
                for name in ("balanced_accuracy", "malignant_auc", "specificity_at_sensitivity_95"):
                    m = overall[name]
                    print(f"  {name}: {m['value']:.3f} [{m['low']:.3f}, {m['high']:.3f}]")
                if not args.no_mlflow:
                    print(f"  MLflow run: {log_to_mlflow(outcome, args.dataset, args.bootstrap)}")
                metric_table.extend(metric_rows(outcome))
                settings_table.append(row)
                done.add((label, head))
        _merge(
            RESULTS_DIR / f"heads_{args.dataset}_validation.csv",
            pd.DataFrame(metric_table).round(4),
            done,
        )
        _merge(
            RESULTS_DIR / f"heads_{args.dataset}_settings.csv", pd.DataFrame(settings_table), done
        )

    print("Paired comparisons (same images, paired bootstrap by lesion)...", flush=True)
    all_keys = sorted(key + suffix for key in backbones.all_keys() for suffix in FEATURES.values())
    pairs = pairs_to_compare(all_keys, list(probes.PROBES))
    paired = pd.DataFrame(paired_rows(frame, args.dataset, args.bootstrap, pairs)).round(4)
    table = RESULTS_DIR / f"heads_{args.dataset}_paired.csv"
    paired.to_csv(table, index=False)
    print(f"Tables in {RESULTS_DIR}: heads_{args.dataset}_validation/settings/paired.csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
