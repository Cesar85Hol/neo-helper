"""How long Neo Helper takes on a computer without a GPU (RQ6, closing of package P4).

The question of RQ6 is whether a research centre with an ordinary computer can
use the project. This command measures, on the processor only:

- each frozen backbone: seconds per image when many images are processed in
  batches (building the vectors of a dataset) and for one case at a time (a
  patient in clinic);
- the reference head (logistic regression with logit adjustment): training on
  all training vectors and prediction;
- the attentive head on all the PanDerm tokens: a short training (one network,
  a few epochs), from which the full training (3 networks, all epochs) is
  extrapolated, and prediction.

It can be repeated with fewer processor threads (``--threads 4``) to imitate a
more modest computer. Results go to ``results/cpu_timing_<dataset>.csv``; each
row says whether the value was measured or extrapolated.

    neo-timing ham10000
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import statistics
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from neo import backbones, paths, probes
from neo.baseline import load_parts

RESULTS_DIR = Path(__file__).resolve().parents[1] / "results"
CPU = torch.device("cpu")
DEFAULT_BACKBONES = ("resnet50_in1k", "vit_base_in21k", "dinov2_vitl14", "panderm_large")
REFERENCE = ("panderm_large", "logistic_la")
ATTENTIVE = ("panderm_large+tokens", "attentive_reg")
ATTENTIVE_EPOCHS_MEASURED = 2


def chosen_settings(backbone: str, head: str, dataset: str) -> dict:
    """The settings that neo-heads chose for this head, read from its table."""
    table = pd.read_csv(RESULTS_DIR / f"heads_{dataset}_settings.csv")
    row = table[(table["backbone"] == backbone) & (table["head"] == head)]
    if row.empty:
        raise ValueError(f"No settings for {backbone} + {head}: run neo-heads first.")
    return json.loads(row["settings"].iloc[0])


def machine() -> dict:
    """What the numbers were measured on."""
    return {
        "machine": platform.machine(),
        "system": f"{platform.system()} {platform.release()}",
        "processor": platform.processor() or platform.machine(),
        "cores": os.cpu_count(),
        "threads": torch.get_num_threads(),
        "torch": torch.__version__,
    }


def time_backbone(key: str, files: list[Path], single: int) -> list[dict]:
    """Seconds per image in batches of 32, and for one image at a time."""
    model = backbones.build(key)
    backbones.embed_images(files[:2], model, CPU, batch_size=2)  # warm-up, not timed
    began = time.perf_counter()
    backbones.embed_images(files, model, CPU, batch_size=32)
    batched = (time.perf_counter() - began) / len(files)
    latencies = []
    for file in files[:single]:
        began = time.perf_counter()
        backbones.embed_images([file], model, CPU, batch_size=1)
        latencies.append(time.perf_counter() - began)
    return [
        _row("backbone", key, "", "seconds per image, batches of 32", batched, len(files)),
        _row(
            "backbone",
            key,
            "",
            "seconds for one case (median)",
            statistics.median(latencies),
            single,
        ),
    ]


def time_vector_head(
    backbone: str, head: str, settings: dict, train: tuple, validation: np.ndarray
) -> list[dict]:
    """Training on all the training vectors, and prediction per image."""
    vectors, diagnosis = train
    began = time.perf_counter()
    model = probes.get_probe(head).build(**settings).fit(vectors, diagnosis)
    fit = time.perf_counter() - began
    began = time.perf_counter()
    model.predict_proba(validation)
    predict = (time.perf_counter() - began) / len(validation)
    return [
        _row("head", backbone, head, "seconds to train on all training images", fit, len(vectors)),
        _row("head", backbone, head, "seconds per image to predict", predict, len(validation)),
    ]


def time_attentive_head(
    settings: dict, train: tuple, validation: probes.TokenSet, seeds: int
) -> list[dict]:
    """A short training on the processor, extrapolated to the full training."""
    tokens, diagnosis = train
    short = {**settings, "epochs": ATTENTIVE_EPOCHS_MEASURED, "seeds": 1}
    began = time.perf_counter()
    model = probes.AttentiveProbe(**short).fit(tokens, diagnosis)
    fit = time.perf_counter() - began
    began = time.perf_counter()
    model.predict_proba(validation)
    predict = (time.perf_counter() - began) / len(validation)
    full = fit / ATTENTIVE_EPOCHS_MEASURED * settings["epochs"] * seeds
    backbone, head = ATTENTIVE
    measured = f"{ATTENTIVE_EPOCHS_MEASURED} epochs, 1 network"
    return [
        _row("head", backbone, head, f"seconds to train ({measured})", fit, len(tokens)),
        _row(
            "head",
            backbone,
            head,
            f"seconds to train ({settings['epochs']} epochs, {seeds} networks)",
            full,
            len(tokens),
            measured=False,
        ),
        _row(
            "head",
            backbone,
            head,
            f"seconds per image to predict ({seeds} networks)",
            predict * seeds,
            len(validation),
            measured=False,
        ),
    ]


def _row(step, backbone, head, what, seconds, images, measured=True) -> dict:
    return {
        "step": step,
        "backbone": backbone,
        "head": head,
        "what": what,
        "seconds": round(float(seconds), 4),
        "images": images,
        "how": "measured" if measured else "extrapolated",
        "threads": torch.get_num_threads(),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("dataset", help="Registry name, e.g. ham10000")
    parser.add_argument("--images", type=int, default=200, help="Validation images to embed.")
    parser.add_argument("--single", type=int, default=20, help="Images timed one at a time.")
    parser.add_argument("--threads", type=int, help="Processor threads (default: all).")
    parser.add_argument("--backbones", help="Comma-separated keys (default: the four PyTorch ones)")
    parser.add_argument("--no-heads", action="store_true", help="Time the backbones only.")
    args = parser.parse_args(argv)

    if args.threads:
        torch.set_num_threads(args.threads)
    facts = machine()
    print("Processor only: " + ", ".join(f"{k} {v}" for k, v in facts.items()), flush=True)
    frame = load_parts(args.dataset)
    train = (frame["split"] == "train").to_numpy()
    val = (frame["split"] == "val").to_numpy()
    root = paths.data_dir()
    files = [root / f for f in frame.loc[val, "file"].head(args.images)]
    keys = args.backbones.split(",") if args.backbones else list(DEFAULT_BACKBONES)
    steps = len(keys) + (0 if args.no_heads else 2)
    rows: list[dict] = []

    for number, key in enumerate(keys, start=1):
        share = 100 * (number - 1) / steps
        print(f"  [{share:3.0f}%] backbone {key} on the processor...", flush=True)
        rows += time_backbone(key, files, args.single)
        print(f"      {rows[-2]['seconds']:.3f} s per image, {rows[-1]['seconds']:.3f} s per case")

    if not args.no_heads:
        images = frame.drop(columns=["split"])
        diagnosis = frame["diagnosis"].to_numpy()
        backbone, head = REFERENCE
        print(f"  [{100 * len(keys) / steps:3.0f}%] head {head} on {backbone}...", flush=True)
        vectors = backbones.cached_vectors(backbone, images, args.dataset)
        rows += time_vector_head(
            backbone,
            head,
            chosen_settings(backbone, head, args.dataset),
            (vectors[train], diagnosis[train]),
            vectors[val],
        )

        backbone, head = ATTENTIVE
        print(f"  [{100 * (len(keys) + 1) / steps:3.0f}%] head {head} on {backbone}...", flush=True)
        stored = backbones.load_tokens(REFERENCE[0], args.dataset)
        tokens = probes.TokenSet.from_array(stored, CPU)
        seeds = probes.FINAL_EXTRAS.get(head, {}).get("seeds", 1)
        rows += time_attentive_head(
            chosen_settings(backbone, head, args.dataset),
            (tokens[train], diagnosis[train]),
            tokens[np.flatnonzero(val)[: args.images]],
            seeds,
        )

    table = pd.DataFrame(rows)
    for name, value in facts.items():
        table[name] = value
    out = RESULTS_DIR / f"cpu_timing_{args.dataset}.csv"
    if out.is_file():  # keep the rows measured with another number of threads
        old = pd.read_csv(out)
        table = pd.concat([old[old["threads"] != torch.get_num_threads()], table])
    table.to_csv(out, index=False)
    print(f"  [100%] done. Table: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
