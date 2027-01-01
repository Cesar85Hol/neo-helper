"""Official ISIC 2018 Task 3 test set: convert to the common registry (package M3-P1).

Published with labels in the HAM10000 release (Harvard Dataverse
doi:10.7910/DVN/DBW86T), in the same 7 classes. It confirms the model choice of
M3-P1 and is never used for training.

Two things to know:

- the lesion identifiers (``HAMTEST_...``) do not follow the HAM10000 ones
  (``HAM_...``), so comparing them says nothing about shared lesions: the check
  is made on the images themselves (``neo-data duplicates``);
- the label file lists 1,512 images, the archive holds 1,511. A label without an
  image is left out, and more than one stops the conversion.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from neo import paths
from neo.data import ham10000, registry
from neo.data.download import extract_zip

KEY = "isic2018_test"
LABELS_FILE = "ISIC2018_Task3_Test_GroundTruth.csv"
IMAGE_ARCHIVE = "ISIC2018_Task3_Test_Images.zip"
IMAGES = Path("raw") / KEY / "ISIC2018_Task3_Test_Images"
KNOWN_MISSING = frozenset({"ISIC_0035068"})  # in the label file, not in the archive


def convert(labels: pd.DataFrame) -> pd.DataFrame:
    """Same columns and classes as HAM10000; only the origin and the paths change."""
    labels = labels[~labels["image_id"].isin(KNOWN_MISSING)].reset_index(drop=True)
    unknown = set(labels["dx"]) - set(registry.HAM10000_CLASSES)
    if unknown:
        raise registry.RegistryError(f"Unknown classes in the ISIC 2018 test set: {unknown}")
    out = ham10000.convert(labels)
    out["uid"] = [f"{KEY}/{i}" for i in labels["image_id"]]
    out["source"] = KEY
    out["file"] = [(IMAGES / f"{i}.jpg").as_posix() for i in labels["image_id"]]
    return out


def build_registry(check_files: bool = True) -> Path:
    """Extract the images, convert the labels and save the registry."""
    folder = ham10000.raw_folder()  # both files belong to the HAM10000 release
    for name in (LABELS_FILE, IMAGE_ARCHIVE):
        if not (folder / name).is_file():
            raise FileNotFoundError(
                f"{folder / name} not found. Download it with: "
                f"neo-data download {ham10000.KEY} --groups isic2018_test --yes"
            )
    if check_files:
        extract_zip(folder / IMAGE_ARCHIVE, paths.subdir("raw") / KEY)
    frame = convert(pd.read_csv(folder / LABELS_FILE))
    registry.validate(frame, check_files=check_files)
    return registry.save(frame, KEY)
