"""DDI (Diverse Dermatology Images): convert the archive to the common registry.

Source: Daneshjou et al., Science Advances 2022 (doi:10.1126/sciadv.abq6147),
Stanford AIMI. 656 clinical photographs of 570 patients, Stanford clinics
2010-2020, every lesion confirmed by histology. Skin phototype in three groups
(I-II, III-IV, V-VI), set by two dermatologists from the clinic records.

The archive is downloaded by hand after registering on Stanford AIMI, and
lives in ``raw/ddi/``. Licence: Stanford University Dataset Research Use
Agreement, read in full on 2026-12-26. Personal, non-commercial research only;
no part of the dataset (images included) may be published, shared or
redistributed; no derivative works; no attempt to re-identify anyone. So the
images, the vectors computed from them and the predictions stay in
``NEO_DATA_DIR``, and no DDI image is shown in documents or dashboards.

The public metadata has no patient, lesion, age, sex or site: each image is
treated as its own lesion, although some patients have more than one image.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from neo import paths
from neo.data import registry
from neo.data.download import extract_zip

KEY = "ddi"
ARCHIVE = "ddidiversedermatologyimages.zip"
METADATA_FILE = "ddi_metadata.csv"
IMAGE_FOLDER = "images"
LICENSE = "Stanford University Dataset Research Use Agreement (non-commercial, no redistribution)"
LICENSE_URL = "https://stanfordaimi.azurewebsites.net/datasets/35866158-8196-48d8-87bf-50dca81df965"
DOI = "10.1126/sciadv.abq6147"

# 'skin_tone' in the source is the Fitzpatrick group.
SKIN_TONE = {12: "1-2", 34: "3-4", 56: "5-6"}

# DDI disease name -> common label. Names not listed here become
# 'other_malignant' or 'other_benign', following the 'malignant' column of DDI.
DIAGNOSIS = {
    # melanocytic nevi
    "melanocytic-nevi": "nv",
    "dysplastic-nevus": "nv",
    "blue-nevus": "nv",
    "atypical-spindle-cell-nevus-of-reed": "nv",
    "pigmented-spindle-cell-nevus-of-reed": "nv",
    # melanoma
    "melanoma": "mel",
    "melanoma-in-situ": "mel",
    "melanoma-acral-lentiginous": "mel",
    "nodular-melanoma-(nm)": "mel",
    # basal cell carcinoma
    "basal-cell-carcinoma": "bcc",
    "basal-cell-carcinoma-nodular": "bcc",
    "basal-cell-carcinoma-superficial": "bcc",
    # actinic keratosis and squamous cell carcinoma in situ (Bowen), as in HAM10000
    "actinic-keratosis": "akiec",
    "squamous-cell-carcinoma-in-situ": "akiec",
    # invasive squamous cell carcinoma
    "squamous-cell-carcinoma": "scc",
    "squamous-cell-carcinoma-keratoacanthoma": "scc",
    # benign keratoses, as in HAM10000
    "seborrheic-keratosis": "bkl",
    "seborrheic-keratosis-irritated": "bkl",
    "solar-lentigo": "bkl",
    "benign-keratosis": "bkl",
    "lichenoid-keratosis": "bkl",
    # dermatofibroma
    "dermatofibroma": "df",
    # vascular lesions, as in HAM10000 (angiomas, pyogenic granuloma, haemorrhage)
    "angioma": "vasc",
    "arteriovenous-hemangioma": "vasc",
    "pyogenic-granuloma": "vasc",
    "hematoma": "vasc",
}


def raw_folder() -> Path:
    return paths.subdir("raw") / KEY


def extract_images() -> int:
    """Extract the archive (images and metadata). Returns the number of files."""
    archive = raw_folder() / ARCHIVE
    if not archive.is_file():
        raise FileNotFoundError(
            f"{archive} not found. DDI is downloaded by hand from Stanford AIMI "
            "(registration needed), see ml/data/README.md."
        )
    return extract_zip(archive, raw_folder() / IMAGE_FOLDER)


def common_label(disease: str, malignant: bool) -> str:
    """The common label of one DDI disease name."""
    if disease in DIAGNOSIS:
        return DIAGNOSIS[disease]
    return "other_malignant" if malignant else "other_benign"


def convert(metadata: pd.DataFrame) -> pd.DataFrame:
    """Convert the DDI metadata table to the common registry format."""
    out = registry.empty_frame(len(metadata))
    files = metadata["DDI_file"].astype(str)
    image_id = files.str.removesuffix(".png").to_numpy()
    malignant = metadata["malignant"].astype(str).str.lower().eq("true").to_numpy()
    disease = metadata["disease"].astype(str).to_numpy()
    diagnosis = [common_label(d, m) for d, m in zip(disease, malignant, strict=True)]

    out["uid"] = [f"{KEY}/{i}" for i in image_id]
    out["source"] = KEY
    out["image_id"] = image_id
    relative = Path("raw") / KEY / IMAGE_FOLDER
    out["file"] = [(relative / f).as_posix() for f in files]
    out["modality"] = "clinical"
    out["diagnosis"] = diagnosis
    out["diagnosis_original"] = disease
    out["malignant"] = [d in registry.MALIGNANT for d in diagnosis]
    out["label_source"] = "histology"  # every DDI lesion was biopsied
    out["lesion_id"] = out["uid"]  # no lesion identifier in the public metadata
    out["centre"] = "stanford"
    out["country"] = "US"
    out["sex"] = "unknown"
    out["fitzpatrick"] = metadata["skin_tone"].astype(int).map(SKIN_TONE).to_numpy()
    out["fitzpatrick_method"] = "in_person"  # two dermatologists, from the clinic records
    out["license"] = LICENSE
    out["license_url"] = LICENSE_URL
    out["source_doi"] = DOI
    return out


def malignancy_disagreements(metadata: pd.DataFrame) -> pd.DataFrame:
    """Diseases where our malignant flag differs from the one written by DDI."""
    frame = convert(metadata)
    theirs = metadata["malignant"].astype(str).str.lower().eq("true").to_numpy()
    differ = frame["malignant"].astype(bool).to_numpy() != theirs
    table = frame.loc[differ, ["diagnosis_original", "diagnosis", "malignant"]]
    return table.value_counts().rename("images").reset_index()


def build_registry(check_files: bool = True) -> Path:
    """Extract the archive, convert the metadata and save the registry."""
    if check_files:
        extract_images()
    metadata_path = raw_folder() / IMAGE_FOLDER / METADATA_FILE
    if not metadata_path.is_file():
        raise FileNotFoundError(f"{metadata_path} not found: extract the DDI archive first.")
    frame = convert(pd.read_csv(metadata_path))
    registry.validate(frame, check_files=check_files)
    return registry.save(frame, KEY)
