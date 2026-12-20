"""Compute the Derm Foundation vectors of every image of a registry (package P4c).

Derm Foundation is a TensorFlow model, so it runs in its own environment
(~/.venvs/neo-helper-tf, defined by ml/tf/pyproject.toml) and not in the
PyTorch environment of the ``neo`` package. This script is the only bridge:
it writes the vectors in the same format as ``neo.backbones.cached_vectors``,
so ``neo-baseline`` and ``neo-heads`` read them like any other backbone.

    UV_PROJECT_ENVIRONMENT="$HOME/.venvs/neo-helper-tf" \\
        uv run --project ml/tf python ml/tf/embed_derm_foundation.py ham10000

The model decodes a PNG and resizes it to 448 x 448 itself (bilinear). To
keep the protocol of the other backbones (short side, then a centred square)
each image is first cut to its centred square, then sent as a lossless PNG.
The output is 6,144 numbers per image, not normalised.
"""

from __future__ import annotations

import argparse
import io
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

KEY = "derm_foundation"
VECTOR_SIZE = 6144


def data_dir() -> Path:
    """Same rule as neo.paths: NEO_DATA_DIR, or ~/neo-helper-data."""
    value = os.environ.get("NEO_DATA_DIR", "").strip()
    return Path(value).expanduser() if value else Path.home() / "neo-helper-data"


def centred_square_png(path: Path) -> bytes:
    """The centred square of the image (side = short side), as PNG bytes."""
    with Image.open(path) as image:
        image = image.convert("RGB")
        width, height = image.size
        side = min(width, height)
        left, top = (width - side) // 2, (height - side) // 2
        square = image.crop((left, top, left + side, top + side))
    buffer = io.BytesIO()
    square.save(buffer, "PNG")
    return buffer.getvalue()


def as_example(png: bytes) -> bytes:
    """The input format of the model: a serialised tf.train.Example with the PNG."""
    import tensorflow as tf

    feature = {"image/encoded": tf.train.Feature(bytes_list=tf.train.BytesList(value=[png]))}
    return tf.train.Example(features=tf.train.Features(feature=feature)).SerializeToString()


def print_progress(done: int, total: int, began: float) -> None:
    elapsed = time.perf_counter() - began
    left = elapsed / done * (total - done) if done else 0.0
    print(
        f"  [{100 * done / total:3.0f}%] {done} / {total} images, about {left / 60:.0f} min left",
        flush=True,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("dataset", help="Registry name, e.g. ham10000")
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--limit", type=int, help="Only the first N images (for a timing test).")
    args = parser.parse_args(argv)

    import tensorflow as tf

    root = data_dir()
    frame = pd.read_csv(root / "registry" / f"{args.dataset}.csv")
    if args.limit:
        frame = frame.head(args.limit)
    weights = root / "weights" / KEY
    if not (weights / "saved_model.pb").is_file():
        print(f"Weights not found in {weights}: run 'neo-data download {KEY} --yes'.")
        return 1
    print(f"Loading Derm Foundation from {weights} ...", flush=True)
    infer = tf.saved_model.load(str(weights)).signatures["serving_default"]

    files = [root / f for f in frame["file"]]
    chunks, began = [], time.perf_counter()
    with ThreadPoolExecutor(8) as pool:
        for start in range(0, len(files), args.batch_size):
            pngs = list(pool.map(centred_square_png, files[start : start + args.batch_size]))
            batch = tf.constant([as_example(p) for p in pngs])
            chunks.append(infer(inputs=batch)["embedding"].numpy().astype(np.float32))
            done = min(start + args.batch_size, len(files))
            if done % (args.batch_size * 10) == 0 or done == len(files):
                print_progress(done, len(files), began)
    vectors = np.concatenate(chunks)
    assert vectors.shape == (len(frame), VECTOR_SIZE), vectors.shape

    suffix = f"_first{args.limit}" if args.limit else ""
    folder = root / "embeddings"
    folder.mkdir(exist_ok=True)
    np.save(folder / f"{KEY}_{args.dataset}{suffix}.npy", vectors)
    frame[["uid"]].to_csv(folder / f"{KEY}_{args.dataset}{suffix}_uids.csv", index=False)
    seconds = time.perf_counter() - began
    print(f"{len(frame)} vectors of {VECTOR_SIZE} numbers in {seconds:.0f} s -> {folder}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
