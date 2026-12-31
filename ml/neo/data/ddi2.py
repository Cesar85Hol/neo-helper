"""DDI-2 (Diverse Dermatology Images 2): convert the archive to the common registry.

Source: Chang et al., J Invest Dermatol 2025 (doi:10.1016/j.jid.2024.09.018),
Stanford AIMI. 665 clinical photographs of 550 self-identified Asian patients,
Stanford dermatology 2012-2022, every diagnosis confirmed by histology. It
gives the patient, the Fitzpatrick skin type, the anatomical site, the sex and
the self-described ethnic background.

The archive is downloaded by hand from Stanford AIMI (Redivis) after accepting
the Research Use Agreement, and lives in ``raw/ddi2/``. The agreement is the
same as for DDI, read in full on 2026-12-31: personal, non-commercial research
only; no part of the dataset may be published, shared or redistributed; no
derivative works; no attempt to re-identify anyone. So the images, their
vectors and the predictions stay in ``NEO_DATA_DIR``, and no DDI-2 image is
shown in documents or dashboards.

The metadata has no lesion identifier: each photo is treated as its own
lesion, and the patient identifier is kept for grouped analyses.
"""

from __future__ import annotations

import base64
import hashlib
from pathlib import Path

import pandas as pd

from neo import paths
from neo.data import registry
from neo.data.download import extract_zip

KEY = "ddi2"
ARCHIVE = "DDI2_ Diverse Dermatology Images- 2_files.zip"
METADATA_FILE = "final_ddi2_asian_spreadsheet.csv"
FILE_LIST = "final_ddi2_asian_photos_no_metadata.csv"  # file names, sizes and MD5s
IMAGE_FOLDER = "images"
LICENSE = (
    "Stanford University DDI-2 Dataset Research Use Agreement (non-commercial, no redistribution)"
)
LICENSE_URL = "https://daneshjoulab.github.io/ddi2-dataset/"
DOI = "10.1016/j.jid.2024.09.018"

# 'diagnosis_general' of DDI-2 -> common label. Names not listed here become
# 'other_malignant' or 'other_benign', following the 'benign_malignant' column.
# Names that join two findings ("Benign nevus, scar") also go to 'other_*'.
DIAGNOSIS = {
    # melanocytic nevi
    "Benign nevus": "nv",
    "Nevus with atypia": "nv",
    "Blue nevus": "nv",
    "Benign acral nevus": "nv",
    "Acral nevus with atypia": "nv",
    "Inflamed nevus with atypia": "nv",
    "Irritated benign nevus": "nv",
    "Inflamed benign nevus": "nv",
    "Conventional and blue nevus": "nv",
    "Benign mucosal nevus": "nv",
    "Spindle cell nevus (Reed nevus)": "nv",
    # melanoma (in situ included, as in DDI)
    "Melanoma": "mel",
    # basal cell carcinoma
    "Basal cell carcinoma": "bcc",
    # actinic keratosis, as in HAM10000 (DDI-2 calls it benign, we count it as akiec)
    "Actinic keratosis": "akiec",
    # squamous cell carcinoma: invasive -> scc, in situ -> akiec (see common_label)
    "Squamous cell carcinoma": "scc",
    # benign keratoses, as in HAM10000
    "Benign keratosis": "bkl",
    "Inflamed benign keratosis": "bkl",
    "Solar lentigo": "bkl",
    "Inflamed solar lentigo": "bkl",
    # dermatofibroma
    "Dermatofibroma": "df",
    # vascular lesions, as in HAM10000
    "Angioma": "vasc",
    "Angiokeratoma": "vasc",
    "Hemangioma": "vasc",
    "Capillary hemangioma": "vasc",
    "Cavernous hemangioma": "vasc",
    "Arteriovenous hemangioma": "vasc",
    "Pyogenic granuloma": "vasc",
}


class UnknownMalignancy(ValueError):
    """A DDI-2 row says neither 'benign' nor 'malignant'."""


def raw_folder() -> Path:
    return paths.subdir("raw") / KEY


def extract_images() -> int:
    """Extract the archive. Returns the number of files."""
    archive = raw_folder() / ARCHIVE
    if not archive.is_file():
        raise FileNotFoundError(
            f"{archive} not found. DDI-2 is downloaded by hand from Stanford AIMI "
            "(registration needed), see ml/data/README.md."
        )
    return extract_zip(archive, raw_folder() / IMAGE_FOLDER)


def in_situ(detailed: str) -> bool:
    """True when the detailed diagnosis says 'in situ' and not 'invasive'.

    'At least in situ' also counts as in situ: the biopsy did not show invasion.
    """
    text = detailed.lower().replace("-", " ")
    return "in situ" in text and "invasive" not in text


def common_label(general: str, detailed: str, malignant: bool) -> str:
    """The common label of one DDI-2 row."""
    label = DIAGNOSIS.get(general)
    if label == "scc" and in_situ(detailed):
        return "akiec"  # squamous cell carcinoma in situ (Bowen), as in HAM10000 and DDI
    if label is not None:
        return label
    return "other_malignant" if malignant else "other_benign"


def match_files(photo_ids: list[str], file_names: list[str]) -> list[str]:
    """The image file of every photo ID.

    The spreadsheet and the archive do not always agree: some files end in
    '.JPG', and some are called '<id>_cropped.jpg' where the spreadsheet says
    '<id>'. So the ID is looked up without case, then with '_cropped' added.
    """
    by_stem: dict[str, str] = {}
    for name in file_names:
        stem = name.rsplit(".", 1)[0].lower()
        if stem in by_stem:
            raise ValueError(f"Two DDI-2 files share the name {stem!r}")
        by_stem[stem] = name
    found = []
    for photo in photo_ids:
        stem = photo.lower()
        name = by_stem.get(stem) or by_stem.get(f"{stem}_cropped")
        if name is None:
            raise FileNotFoundError(f"No DDI-2 image for photo ID {photo!r}")
        found.append(name)
    if len(set(found)) != len(found):
        raise ValueError("Two DDI-2 photo IDs point to the same image file")
    return found


def fitzpatrick(value: str) -> str:
    """'3, 4' -> '3-4'; '3' stays '3'."""
    parts = [p.strip() for p in str(value).split(",")]
    return "-".join(parts)


def ethnicity(metadata: pd.DataFrame) -> list[str]:
    """The self-described background when given, else the self-reported race."""
    described = metadata["self_described_ethnic_background"]
    return described.where(described.notna(), metadata["race"]).astype(str).tolist()


def convert(metadata: pd.DataFrame, file_names: list[str]) -> pd.DataFrame:
    """Convert the DDI-2 spreadsheet to the common registry format."""
    side = metadata["benign_malignant"].astype(str).str.strip().str.lower()
    bad = sorted(set(side) - {"benign", "malignant"})
    if bad:
        raise UnknownMalignancy(f"DDI-2 'benign_malignant' has unknown value(s) {bad}")
    malignant = side.eq("malignant").to_numpy()
    general = metadata["diagnosis_general"].astype(str).str.strip().to_numpy()
    detailed = metadata["diagnosis_detailed"].astype(str).str.strip().to_numpy()
    photo_ids = metadata["photo_id"].astype(str).str.strip().tolist()
    files = match_files(photo_ids, file_names)

    out = registry.empty_frame(len(metadata))
    out["uid"] = [f"{KEY}/{p}" for p in photo_ids]
    out["source"] = KEY
    out["image_id"] = photo_ids
    relative = Path("raw") / KEY / IMAGE_FOLDER
    out["file"] = [(relative / f).as_posix() for f in files]
    out["modality"] = "clinical"
    rows = zip(general, detailed, malignant, strict=True)
    diagnosis = [common_label(g, d, m) for g, d, m in rows]
    out["diagnosis"] = diagnosis
    out["diagnosis_original"] = detailed
    out["malignant"] = [d in registry.MALIGNANT for d in diagnosis]
    out["label_source"] = "histology"  # every DDI-2 diagnosis was confirmed by histology
    out["lesion_id"] = out["uid"]  # no lesion identifier in the metadata
    out["patient_id"] = [f"{KEY}/{p}" for p in metadata["deidentified_patient_id"].astype(str)]
    out["centre"] = "stanford"
    out["country"] = "US"
    sex = metadata["sex"].astype(str).str.strip().str.lower()
    out["sex"] = sex.where(sex.isin(["female", "male"]), "unknown").to_numpy()
    out["site"] = metadata["anatomical_site_general"].to_numpy()
    out["fitzpatrick"] = [fitzpatrick(v) for v in metadata["fitzpatrick_skin_type"]]
    out["fitzpatrick_method"] = "unknown"  # confirmed by two dermatologists; how is not stated
    out["ethnicity_self_reported"] = ethnicity(metadata)
    out["license"] = LICENSE
    out["license_url"] = LICENSE_URL
    out["source_doi"] = DOI
    return out


def malignancy_disagreements(metadata: pd.DataFrame, file_names: list[str]) -> pd.DataFrame:
    """Rows where our malignant flag differs from the 'benign_malignant' of DDI-2."""
    frame = convert(metadata, file_names)
    theirs = metadata["benign_malignant"].astype(str).str.strip().str.lower().eq("malignant")
    differ = frame["malignant"].astype(bool).to_numpy() != theirs.to_numpy()
    table = frame.loc[differ, ["diagnosis_original", "diagnosis", "malignant"]]
    return table.value_counts().rename("images").reset_index()


def check_md5(file_list: pd.DataFrame, folder: Path) -> list[str]:
    """Files whose MD5 differs from the one in the DDI-2 file list (base64)."""
    wrong = []
    for name, expected in zip(file_list["file_name"], file_list["md5_hash"], strict=True):
        digest = hashlib.md5((folder / name).read_bytes()).digest()
        if base64.b64encode(digest).decode() != expected:
            wrong.append(name)
    return wrong


def build_registry(check_files: bool = True) -> Path:
    """Extract the archive, check the MD5s, convert the metadata and save the registry."""
    folder = raw_folder()
    file_list = pd.read_csv(folder / FILE_LIST)
    if check_files:
        extract_images()
        wrong = check_md5(file_list, folder / IMAGE_FOLDER)
        if wrong:
            raise ValueError(f"{len(wrong)} DDI-2 image(s) differ from their MD5, e.g. {wrong[0]}")
    metadata = pd.read_csv(folder / METADATA_FILE, dtype={"photo_id": str})
    frame = convert(metadata, file_list["file_name"].astype(str).tolist())
    registry.validate(frame, check_files=check_files)
    return registry.save(frame, KEY)
