"""Derm7pt (seven-point checklist dataset): convert the archive to the common registry.

Source: Kawahara, Daneshvar, Argenziano and Hamarneh, IEEE Journal of
Biomedical and Health Informatics 2019 (doi:10.1109/JBHI.2018.2824327).
1,011 cases from the Interactive Atlas of Dermoscopy, each with one clinical
and one dermoscopic image, the diagnosis and the seven-point criteria.

The archive is downloaded by hand after registering (derm.cs.sfu.ca) and
lives in ``raw/derm7pt/``. Licence: CC BY-NC-ND 4.0, academic research only,
images not redistributed; Dr. Giuseppe Argenziano retains all rights.

Two rows per case (clinical and dermoscopic), with the case as lesion. In 9
cases the clinical image is missing and the dermoscopic one was put in its
place: those cases have only the dermoscopic row. The seven-point criteria are
saved in a side table, ``registry/derm7pt_criteria.csv``, for the checks of
the explanations (milestone 3).
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from neo import paths
from neo.data import registry
from neo.data.download import extract_zip

KEY = "derm7pt"
ARCHIVE = "release_v0.zip"
RELEASE = "release_v0"
LICENSE = "CC BY-NC-ND 4.0"
LICENSE_URL = "https://creativecommons.org/licenses/by-nc-nd/4.0/"
DOI = "10.1109/JBHI.2018.2824327"

# Derm7pt diagnosis -> common label.
DIAGNOSIS = {
    "clark nevus": "nv",
    "reed or spitz nevus": "nv",
    "dermal nevus": "nv",
    "blue nevus": "nv",
    "congenital nevus": "nv",
    "combined nevus": "nv",
    "recurrent nevus": "nv",
    "melanoma": "mel",
    "melanoma (in situ)": "mel",
    "melanoma (less than 0.76 mm)": "mel",
    "melanoma (0.76 to 1.5 mm)": "mel",
    "melanoma (more than 1.5 mm)": "mel",
    "melanoma metastasis": "mel",
    "basal cell carcinoma": "bcc",
    "seborrheic keratosis": "bkl",
    "lentigo": "bkl",
    "dermatofibroma": "df",
    "vascular lesion": "vasc",
    "melanosis": "other_benign",
    "miscellaneous": "other",  # the source does not say what these 8 cases are
}

# 'management' -> how the diagnosis was most likely reached. Excised lesions
# are assumed to be confirmed by histology (not stated per case in the data).
LABEL_SOURCE = {
    "excision": "histology",
    "clinical follow up": "follow_up",
    "no further examination": "unknown",
}

CRITERIA = (
    "seven_point_score",
    "pigment_network",
    "streaks",
    "pigmentation",
    "regression_structures",
    "dots_and_globules",
    "blue_whitish_veil",
    "vascular_structures",
    "level_of_diagnostic_difficulty",
    "elevation",
)


def raw_folder() -> Path:
    return paths.subdir("raw") / KEY


def extract_images() -> int:
    """Extract the archive. Returns the number of files."""
    archive = raw_folder() / ARCHIVE
    if not archive.is_file():
        raise FileNotFoundError(
            f"{archive} not found. Derm7pt is downloaded by hand after registering "
            "(derm.cs.sfu.ca), see ml/data/README.md."
        )
    return extract_zip(archive, raw_folder())


def _image_id(path: str) -> str:
    """'NEL/Nel026.jpg' -> 'NEL_Nel026': the folder keeps names unique."""
    return Path(path).with_suffix("").as_posix().replace("/", "_")


def _rows(meta: pd.DataFrame):
    """One (case, modality, image path) per image, the clinical one first."""
    for case in meta.itertuples(index=False):
        if case.clinic != case.derm:
            yield case, "clinical", case.clinic
        yield case, "dermoscopic", case.derm


def convert(meta: pd.DataFrame) -> pd.DataFrame:
    """Convert the Derm7pt metadata table to the common registry format."""
    rows = list(_rows(meta))
    out = registry.empty_frame(len(rows))
    image_id = [_image_id(path) for _, _, path in rows]
    diagnosis = [DIAGNOSIS[case.diagnosis] for case, _, _ in rows]

    out["uid"] = [f"{KEY}/{i}" for i in image_id]
    out["source"] = KEY
    out["image_id"] = image_id
    relative = Path("raw") / KEY / RELEASE / "images"
    out["file"] = [(relative / path).as_posix() for _, _, path in rows]
    out["modality"] = [modality for _, modality, _ in rows]
    out["diagnosis"] = diagnosis
    out["diagnosis_original"] = [case.diagnosis for case, _, _ in rows]
    out["malignant"] = [pd.NA if d == "other" else d in registry.MALIGNANT for d in diagnosis]
    out["label_source"] = [LABEL_SOURCE[case.management] for case, _, _ in rows]
    out["lesion_id"] = [f"{KEY}/case{case.case_num}" for case, _, _ in rows]
    out["centre"] = "atlas_of_dermoscopy"
    out["sex"] = [case.sex if case.sex in ("female", "male") else "unknown" for case, _, _ in rows]
    out["site"] = [case.location for case, _, _ in rows]
    out["fitzpatrick_method"] = "unknown"
    out["license"] = LICENSE
    out["license_url"] = LICENSE_URL
    out["source_doi"] = DOI
    return out


def criteria_table(meta: pd.DataFrame) -> pd.DataFrame:
    """The seven-point criteria of each case, one row per image of the registry."""
    rows = list(_rows(meta))
    table = pd.DataFrame([{name: getattr(case, name) for name in CRITERIA} for case, _, _ in rows])
    table.insert(0, "uid", [f"{KEY}/{_image_id(path)}" for _, _, path in rows])
    return table


def build_registry(check_files: bool = True) -> Path:
    """Extract the archive, convert the metadata and save the registry."""
    if check_files:
        extract_images()
    meta_path = raw_folder() / RELEASE / "meta" / "meta.csv"
    if not meta_path.is_file():
        raise FileNotFoundError(f"{meta_path} not found: extract the Derm7pt archive first.")
    meta = pd.read_csv(meta_path, keep_default_na=False)
    frame = convert(meta)
    registry.validate(frame, check_files=check_files)
    criteria = paths.subdir("registry", create=True) / f"{KEY}_criteria.csv"
    criteria_table(meta).to_csv(criteria, index=False)
    return registry.save(frame, KEY)
