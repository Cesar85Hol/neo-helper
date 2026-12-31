"""Does cropping the image around the lesion help the classifier? (package M3-P1, test C)

    neo-crop            # about 10 minutes: vectors of the cropped images, then the comparison

The crop uses the lesion masks published with HAM10000 (Tschandl et al., Nature
Medicine 2020), so it shows what a *good* segmentation could give at best. The
reference head (PanDerm class token + ``logistic_la``) is tuned in the same way
on full and on cropped images and compared on the same validation images with
the paired bootstrap by lesion. The test part is never read.
"""

from __future__ import annotations

import argparse
import io
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from PIL import Image

from neo import backbones, metrics, paths, probes
from neo import device as devices
from neo.baseline import RESULTS_DIR, load_parts

MASK_ARCHIVE = "HAM10000_segmentations_lesion_tschandl.zip"
MARGIN = 0.2  # skin kept around the lesion, as a share of its longer side
HEAD = "logistic_la"


def lesion_box(mask: np.ndarray, margin: float = MARGIN) -> tuple[int, int, int, int]:
    """Square box (left, top, right, bottom) around the lesion, inside the image.

    The side is the longer side of the lesion plus the margin on both sides,
    at most the shorter side of the image. An empty mask gives the centred
    square, the same view as the uncropped baseline.
    """
    height, width = mask.shape
    rows, columns = np.flatnonzero(mask.any(axis=1)), np.flatnonzero(mask.any(axis=0))
    shorter = min(height, width)
    if len(rows) == 0:
        side, middle_y, middle_x = shorter, height / 2, width / 2
    else:
        longer = max(rows[-1] - rows[0] + 1, columns[-1] - columns[0] + 1)
        side = min(shorter, int(np.ceil(longer * (1 + 2 * margin))))
        middle_y, middle_x = (rows[0] + rows[-1] + 1) / 2, (columns[0] + columns[-1] + 1) / 2
    left = int(np.clip(round(middle_x - side / 2), 0, width - side))
    top = int(np.clip(round(middle_y - side / 2), 0, height - side))
    return left, top, left + side, top + side


def read_boxes(archive: Path, image_ids: list[str]) -> list[tuple[int, int, int, int]]:
    """Box of every image, read from the mask archive without extracting it."""
    with zipfile.ZipFile(archive) as masks:
        names = {
            Path(n).name.removesuffix("_segmentation.png"): n
            for n in masks.namelist()
            if n.endswith("_segmentation.png")
        }
        missing = [i for i in image_ids if i not in names]
        if missing:
            raise FileNotFoundError(f"{len(missing)} images have no mask, e.g. {missing[:3]}")
        boxes = []
        for image_id in image_ids:
            with Image.open(io.BytesIO(masks.read(names[image_id]))) as mask:
                boxes.append(lesion_box(np.asarray(mask.convert("L")) > 127))
    return boxes


def embed_crops(files, boxes, model, device, batch_size: int = 32) -> np.ndarray:
    """Class token of every cropped image."""
    prepare = backbones.preprocess(model)

    def load(job) -> torch.Tensor:
        path, box = job
        with Image.open(path) as image:
            return prepare(image.convert("RGB").crop(box))

    model = model.to(device)
    jobs, chunks, began = list(zip(files, boxes, strict=True)), [], time.perf_counter()
    with ThreadPoolExecutor(8) as pool, torch.inference_mode():
        for start in range(0, len(jobs), batch_size):
            batch = torch.stack(list(pool.map(load, jobs[start : start + batch_size])))
            chunks.append(model(batch.to(device)).float().cpu())
            done = min(start + batch_size, len(jobs))
            if done % (batch_size * 20) == 0 or done == len(jobs):
                backbones.print_progress(done, len(jobs), began)
    return torch.cat(chunks).numpy()


def compare(frame: pd.DataFrame, full: np.ndarray, cropped: np.ndarray, rounds: int):
    """Tune the reference head on each version and compare them on validation."""
    train = (frame["split"] == "train").to_numpy()
    valid = (frame["split"] == "val").to_numpy()
    diagnosis, lesions = frame["diagnosis"].to_numpy(), frame["lesion_id"].to_numpy()
    probabilities, rows = {}, []
    for name, vectors in (("full", full), ("crop", cropped)):
        tuned = probes.tune(HEAD, vectors[train], diagnosis[train], lesions[train])
        probabilities[name] = tuned.predict_proba(vectors[valid])
        values = metrics.evaluate(
            diagnosis[valid], probabilities[name], tuned.classes, lesions[valid], rounds=rounds
        )
        loss = probes.balanced_log_loss(diagnosis[valid], probabilities[name], tuned.classes)
        rows += [{"version": name, "metric": m, **v} for m, v in values.items()]
        rows.append({"version": name, "metric": "balanced_log_loss", "value": loss})
    paired = metrics.paired_difference(
        diagnosis[valid],
        probabilities["crop"],
        probabilities["full"],
        tuned.classes,
        lesions[valid],
        rounds=rounds,
    )
    return pd.DataFrame(rows), pd.DataFrame([{"metric": m, **v} for m, v in paired.items()])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--backbone", default="panderm_large", choices=sorted(backbones.BACKBONES))
    parser.add_argument("--bootstrap", type=int, default=metrics.DEFAULT_BOOTSTRAP)
    parser.add_argument("--device", default="auto", choices=devices.CHOICES)
    arguments = parser.parse_args(argv)
    source, key = "ham10000", arguments.backbone
    everything = load_parts(source)
    full = backbones.cached_vectors(key, everything.drop(columns=["split"]), source)
    used = everything["split"].isin(["train", "val"]).to_numpy()  # the test part stays closed
    frame = everything[used].reset_index(drop=True)
    saved, listed = backbones.vectors_paths(key, f"{source}_lesion_crop")
    uids = frame["uid"].tolist()
    if saved.is_file() and listed.is_file() and pd.read_csv(listed)["uid"].tolist() == uids:
        cropped = np.load(saved)
    else:
        archive = paths.subdir("raw") / source / MASK_ARCHIVE
        boxes = read_boxes(archive, frame["image_id"].tolist())
        files = [paths.data_dir() / f for f in frame["file"]]
        device = devices.select_device(arguments.device)
        cropped = embed_crops(files, boxes, backbones.build(key), device)
        np.save(saved, cropped)
        frame[["uid"]].to_csv(listed, index=False)
    table, paired = compare(frame, full[used], cropped, arguments.bootstrap)
    table.to_csv(RESULTS_DIR / "crop_ham10000_validation.csv", index=False)
    paired.to_csv(RESULTS_DIR / "crop_ham10000_paired.csv", index=False)
    print(table.round(4).to_string(index=False))
    print("\nCrop minus full image, same validation images:")
    print(paired.round(4).to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
