"""BCN20000: convert the Figshare copy to the common registry (package P5c).

Source: Hernandez-Perez et al., Scientific Data 2024 (doi:10.1038/s41597-024-03387-w);
files on Figshare (doi:10.6084/m9.figshare.24140028), CC BY 4.0. Dermoscopic
images from the Hospital Clinic of Barcelona, 2010-2016, chosen to be hard
(nails, mucosa, large or poorly pigmented lesions).

Only the training part is used: its 12,413 images have a diagnosis. The 6,533
test images have none in the public metadata, so they cannot measure accuracy.
The training part is an external test set for us, never used to train.

Labels: the paper says every melanoma and every other malignancy was confirmed
by histology; benign lesions by histology, confocal microscopy, consensus of two
experts or follow-up, but the metadata does not say which. So MEL, BCC and SCC
count as histology and the rest as unknown. Whether SCC includes in situ
carcinoma is not stated: it maps to ``scc`` (flagged in the docs).
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from neo import paths
from neo.data import registry
from neo.data.download import extract_zip
from neo.data.sources import BCN20000

KEY = BCN20000.key
ARCHIVE = "BCN_20k_train.zip"
METADATA_FILE = "bcn_20k_train.csv"
IMAGE_FOLDER = "bcn_20k_train"  # the folder inside the archive

# BCN20000 class -> common label (the BCN classes follow ISIC 2019).
DIAGNOSIS = {
    "NV": "nv",
    "MEL": "mel",
    "BCC": "bcc",
    "BKL": "bkl",
    "AK": "akiec",
    "SCC": "scc",
    "DF": "df",
    "VASC": "vasc",
}
# Classes whose label the paper says always comes from histology.
HISTOLOGY = {"MEL", "BCC", "SCC"}


class UnknownDiagnosis(ValueError):
    """A BCN20000 class that the mapping does not cover."""


def raw_folder() -> Path:
    return paths.subdir("raw") / KEY


def extract_images() -> int:
    archive = raw_folder() / ARCHIVE
    if not archive.is_file():
        raise FileNotFoundError(f"{archive} not found: run 'neo-data download {KEY} --yes'.")
    return extract_zip(archive, raw_folder())


def convert(metadata: pd.DataFrame) -> pd.DataFrame:
    """Convert the training metadata of BCN20000 to the common registry format."""
    unknown = sorted(set(metadata["diagnosis"].dropna()) - set(DIAGNOSIS))
    if unknown or metadata["diagnosis"].isna().any():
        raise UnknownDiagnosis(f"No common label for the BCN20000 class(es) {unknown or ['empty']}")

    out = registry.empty_frame(len(metadata))
    files = metadata["bcn_filename"].astype(str)
    image_id = files.str.removesuffix(".jpg").to_numpy()
    original = metadata["diagnosis"].astype(str)
    diagnosis = original.map(DIAGNOSIS).to_numpy()
    relative = Path("raw") / KEY / IMAGE_FOLDER

    out["uid"] = [f"{KEY}/{i}" for i in image_id]
    out["source"] = KEY
    out["image_id"] = image_id
    out["file"] = [(relative / f).as_posix() for f in files]
    out["modality"] = "dermoscopic"
    out["diagnosis"] = diagnosis
    out["diagnosis_original"] = original.to_numpy()
    out["malignant"] = [d in registry.MALIGNANT for d in diagnosis]
    out["label_source"] = ["histology" if d in HISTOLOGY else "unknown" for d in original]
    out["lesion_id"] = metadata["lesion_id"].astype(str).to_numpy()
    out["centre"] = "hospital_clinic_barcelona"
    out["country"] = "ES"
    out["age"] = metadata["age_approx"].to_numpy()
    sex = metadata["sex"].where(metadata["sex"].isin(["female", "male"]), "unknown")
    out["sex"] = sex.to_numpy()
    out["site"] = metadata["anatom_site_general"].to_numpy()
    out["license"] = BCN20000.license
    out["license_url"] = BCN20000.license_url
    out["source_doi"] = BCN20000.doi
    return out


def build_registry(check_files: bool = True) -> Path:
    metadata_path = raw_folder() / METADATA_FILE
    if not metadata_path.is_file():
        raise FileNotFoundError(f"{metadata_path} not found: run 'neo-data download {KEY} --yes'.")
    if check_files:
        extract_images()
    frame = convert(pd.read_csv(metadata_path))
    registry.validate(frame, check_files=check_files)
    return registry.save(frame, KEY)
