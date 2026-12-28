"""Collections of the ISIC Archive (package P5b): manifest and image download.

The ISIC Archive publishes each collection through a public API: one record
per image with its metadata, its licence and the address of the JPEG file.
There is one file per image (thousands per collection), so the files are not
listed in ``sources.py``; instead each collection is pinned here by its number
of images, their total size and a digest of the sorted ``isic_id:size`` lines,
read on the date in ``CHECKED``. A dry run reads the live manifest and stops
if it no longer matches the pin.

    neo-data isic hiba                 # dry run: images, size, what is on disk
    neo-data isic hiba --yes           # download the images and save the manifest

On disk: ``raw/<key>/manifest.json`` (the API records, as read) and
``raw/<key>/images/<isic_id>.jpg``. The API gives no checksum. Each image is
checked twice: the MD5 of the bytes must equal the ETag sent by the S3 server
(transfer check), and the size without the licence blocks must equal the size
in the API record (same image as registered). Since December 2026 the served
JPEGs carry an XMP and a Photoshop/IPTC block with licence and attribution,
about 3.2 kB that the API size does not count. A download is written to a
``.part`` file first.
"""

from __future__ import annotations

import hashlib
import json
import re
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from neo import paths
from neo.data import registry
from neo.data.download import USER_AGENT, DownloadError, free_space, human_size

API = "https://api.isic-archive.com/api/v2"
IMAGE_HOST = "isic-archive.s3.us-east-1.amazonaws.com"  # the only host images are taken from
CHECKED = "2026-12-27"
MANIFEST = "manifest.json"
IMAGE_FOLDER = "images"
WORKERS = 8
HEADER_BYTES = 65536  # enough to hold the JPEG blocks before the image data


@dataclass(frozen=True)
class Collection:
    """One ISIC Archive collection, pinned on ``CHECKED``."""

    key: str  # short name, also the registry source
    collection_id: int
    title: str
    doi: str  # DOI of the collection; for PAD-UFES-20 the data descriptor
    license: str  # licence of the images as the API gives it (no version number)
    images: int
    size: int  # bytes of all full-size images
    digest: str  # SHA-256 of the sorted "isic_id:size" lines
    note: str = ""


COLLECTIONS = {
    c.key: c
    for c in (
        # Three ISIC collections hold the HIBA images: 175 and 176 are the same
        # 1,635 images, 251 ("2019-2022", DOI 10.34970/587329) is a subset of
        # 1,616. The largest one is used.
        Collection(
            "hiba",
            175,
            "HIBA Skin Lesions (Hospital Italiano de Buenos Aires)",
            "10.34970/559884",
            "CC BY",
            1635,
            545369279,
            "d198bfe7a24ca7b28d7489436528dda671226148cc11d16896e8a9c158298ac0",
            "same images as collection 176; collection 251 is a subset",
        ),
        Collection(
            "pad_ufes_20",
            406,
            "PAD-UFES-20 (smartphone clinical images, Brazil)",
            "10.1016/j.dib.2020.106221",
            "CC BY",
            2298,
            230324493,
            "6678b855a0638aba0ce2fe23bdb9a4f627defd4628b8707018051959f60310e2",
            "the ISIC collection is not locked: the pin detects changes",
        ),
        Collection(
            "bald",
            410,
            "BRAAFF-Annotated Acral Lesions Dataset (BALD)",
            "10.34970/669187",
            "CC BY-NC",
            666,
            12451388,
            "6df4c8ec483d15a672fc032450fed745e6bb6d62daa36abc14609583de91aa57",
            "no lesion or patient ID; 600 x 450 images from several sources",
        ),
        Collection(
            "chile_sk",
            534,
            "Clonal seborrheic keratoses, Pontificia Universidad Catolica de Chile",
            "10.34970/478917",
            "CC BY",
            150,
            36307260,
            "e262d3cf892a90df27fe72050b0742b59817963c492c5a8538ec5f538917bb4b",
            "also part of collection 476, whose 150 control images come from other sets",
        ),
        Collection(
            "derm12345",
            399,
            "DERM12345 dermoscopic images",
            "10.34970/705541",
            "CC BY",
            12345,
            1858444758,
            "342a87ceb0f49cef22f3f3cdb88abf06853399335a5408c4b6c91e4bcdd6e715",
            "collected in Turkiye (Sci Data 2024); patient ID, no lesion ID",
        ),
        Collection(
            "mskcc_skin_tone",
            413,
            "MSKCC Skin Tone Labeling Dataset",
            "10.34970/962049",
            "CC BY",
            4879,
            5853214484,
            "ca18d4c39902ef2110e3d914971d1974a145f0781f71951396642133ea53fc05",
            "64 patients, all benign without a diagnosis: skin tone only",
        ),
    )
}


class ManifestChanged(RuntimeError):
    """The live collection no longer matches the pinned one."""


def folder(key: str) -> Path:
    return paths.subdir("raw") / key


def fetch_manifest(collection: Collection) -> list[dict]:
    """Read every image record of a collection from the API (metadata only)."""
    url: str | None = f"{API}/images/search/?collections={collection.collection_id}&limit=100"
    records: list[dict] = []
    while url:
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(request, timeout=60) as response:
            page = json.load(response)
        records += page["results"]
        url = page["next"]
    return records


def manifest_digest(records: list[dict]) -> str:
    lines = sorted(f"{r['isic_id']}:{r['files']['full']['size']}" for r in records)
    return hashlib.sha256("\n".join(lines).encode()).hexdigest()


def check_manifest(collection: Collection, records: list[dict]) -> None:
    """Stop if the records differ from the pin, or point to an unexpected host."""
    size = sum(r["files"]["full"]["size"] for r in records)
    if (len(records), size, manifest_digest(records)) != (
        collection.images,
        collection.size,
        collection.digest,
    ):
        raise ManifestChanged(
            f"{collection.key}: the ISIC collection {collection.collection_id} changed since "
            f"{CHECKED} ({len(records)} images, {size} bytes; pinned {collection.images} images, "
            f"{collection.size} bytes). Check it and update the pin in isic.py."
        )
    for record in records:
        host = urllib.parse.urlparse(record["files"]["full"]["url"]).hostname
        if host != IMAGE_HOST:
            raise ManifestChanged(f"{record['isic_id']}: image on unexpected host {host!r}")


def image_path(key: str, isic_id: str) -> Path:
    return folder(key) / IMAGE_FOLDER / f"{isic_id}.jpg"


# JPEG blocks added by the ISIC Archive to the served files (licence, attribution).
_ADDED_BLOCKS = ((0xE1, b"http://ns.adobe.com/xap/1.0/\x00"), (0xED, b"Photoshop 3.0\x00"))


def registered_size(header: bytes, file_size: int) -> int:
    """File size minus the XMP and Photoshop blocks: the size the API records.

    ``header`` is the start of the JPEG (the blocks sit before the image data).
    """
    size, i = file_size, 2
    while i + 4 <= len(header) and header[i] == 0xFF and header[i + 1] != 0xDA:
        marker, length = header[i + 1], int.from_bytes(header[i + 2 : i + 4], "big")
        payload = header[i + 4 : i + 4 + 32]
        if any(marker == m and payload.startswith(tag) for m, tag in _ADDED_BLOCKS):
            size -= 2 + length
        i += 2 + length
    return size


def _is_complete(path: Path, expected: int) -> bool:
    if not path.is_file():
        return False
    with path.open("rb") as handle:
        header = handle.read(HEADER_BYTES)
    return registered_size(header, path.stat().st_size) == expected


def missing(key: str, records: list[dict]) -> list[dict]:
    """Records whose image is not on disk as registered (see ``registered_size``)."""
    return [
        r
        for r in records
        if not _is_complete(image_path(key, r["isic_id"]), r["files"]["full"]["size"])
    ]


def _download_image(key: str, record: dict) -> None:
    target = image_path(key, record["isic_id"])
    partial = target.with_name(target.name + ".part")
    expected = record["files"]["full"]["size"]
    request = urllib.request.Request(
        record["files"]["full"]["url"], headers={"User-Agent": USER_AGENT}
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        data = response.read()
        etag = response.headers.get("ETag", "").strip('"')
    if re.fullmatch(r"[0-9a-f]{32}", etag) and hashlib.md5(data).hexdigest() != etag:
        raise DownloadError(f"{record['isic_id']}: MD5 differs from the server ETag")
    got = registered_size(data[:HEADER_BYTES], len(data))
    if got != expected:
        raise DownloadError(
            f"{record['isic_id']}: expected {expected} bytes without the licence blocks, "
            f"got {got} ({len(data)} in all)"
        )
    partial.write_bytes(data)
    partial.replace(target)


def download(key: str, records: list[dict], workers: int = WORKERS) -> int:
    """Download the missing images with a % progress line; returns how many were fetched."""
    todo = missing(key, records)
    (folder(key) / IMAGE_FOLDER).mkdir(parents=True, exist_ok=True)
    (folder(key) / MANIFEST).write_text(json.dumps(records, indent=1, ensure_ascii=False))
    total = sum(r["files"]["full"]["size"] for r in todo)
    done_bytes, next_report = 0, 0.05
    with ThreadPoolExecutor(max_workers=workers) as pool:
        jobs = {pool.submit(_download_image, key, r): r for r in todo}
        for count, job in enumerate(as_completed(jobs), start=1):
            job.result()  # re-raise a failed download
            done_bytes += jobs[job]["files"]["full"]["size"]
            if total and done_bytes / total >= next_report:
                print(
                    f"  {key}: {done_bytes / total:4.0%} ({count}/{len(todo)} images, "
                    f"{human_size(done_bytes)} of {human_size(total)})",
                    flush=True,
                )
                next_report += 0.05
    return len(todo)


def load_manifest(key: str) -> list[dict]:
    """The manifest saved by the download, for the registry converter."""
    path = folder(key) / MANIFEST
    if not path.is_file():
        raise FileNotFoundError(f"No manifest in {path}. Download first: neo-data isic {key} --yes")
    return json.loads(path.read_text())


def run(keys: list[str], yes: bool) -> int:
    """The ``neo-data isic`` command: dry run, or download with ``yes``."""
    plans = []
    for key in keys:
        collection = COLLECTIONS[key]
        print(f"{collection.key}: {collection.title}")
        print(
            f"  ISIC collection {collection.collection_id}; DOI {collection.doi}; "
            f"licence {collection.license}"
        )
        if collection.note:
            print(f"  note: {collection.note}")
        records = fetch_manifest(collection)
        check_manifest(collection, records)
        todo = missing(key, records)
        size = sum(r["files"]["full"]["size"] for r in todo)
        print(
            f"  {len(records)} images, {human_size(collection.size)}; manifest matches the pin "
            f"of {CHECKED}; to download: {len(todo)} images, {human_size(size)}"
        )
        plans.append((key, records, size))
    total = sum(p[2] for p in plans)
    space = free_space(paths.subdir("raw"))
    print(f"To download in all: {human_size(total)}; free disk space: {human_size(space)}")
    if total == 0:
        print("Nothing to download.")
        return 0
    if not yes:
        print("Dry run: only the manifests were read. Add --yes to download.")
        return 0
    if total > space:
        print("Not enough free disk space.")
        return 1
    for key, records, _ in plans:
        print(f"Downloading {key} ...", flush=True)
        fetched = download(key, records)
        print(f"  {key}: {fetched} images downloaded, all with the expected size", flush=True)
    return 0


# --- Conversion to the common registry -------------------------------------

# Where each collection was acquired; country is empty when the collection
# gathers several countries or the API does not say.
ORIGIN = {
    "hiba": ("hospital_italiano_buenos_aires", "AR"),
    "pad_ufes_20": ("ufes_pad", "BR"),
    "bald": ("braaff_multicentre", None),
    "chile_sk": ("puc_chile", "CL"),
    "derm12345": ("derm12345_turkiye", "TR"),  # Yilmaz et al., Sci Data 2024
    "mskcc_skin_tone": ("mskcc", "US"),
}

# ISIC diagnoses form a hierarchy (diagnosis_1 = benign / malignant /
# indeterminate, then finer levels). The deepest known level decides.
DIAGNOSIS_3 = {
    "Nevus": "nv",
    "Lentigo simplex": "nv",
    "Melanoma, NOS": "mel",
    "Melanoma Invasive": "mel",
    "Melanoma in situ": "mel",
    "Basal cell carcinoma": "bcc",
    "Squamous cell carcinoma, NOS": "scc",
    "Squamous cell carcinoma in situ": "akiec",
    "Solar or actinic keratosis": "akiec",
    "Seborrheic keratosis": "bkl",
    "Solar lentigo": "bkl",
    "Ink-spot lentigo": "bkl",
    "Lichen planus like keratosis": "bkl",
    "Dermatofibroma": "df",
    "Hemangioma": "vasc",
    "Angiokeratoma": "vasc",
    "Lymphangioma": "vasc",
    "Pyogenic granuloma": "vasc",
    "Vascular spider": "vasc",
    "Kaposi sarcoma": "other_malignant",
    "Dermatofibrosarcoma protuberans": "other_malignant",
    "Paget disease": "other_malignant",
}
DIAGNOSIS_2 = {"Benign soft tissue proliferations - Vascular": "vasc"}
DIAGNOSIS_1 = {"Benign": "other_benign", "Malignant": "other_malignant"}

LABEL_SOURCE = {
    "histopathology": "histology",
    "single image expert consensus": "consensus",
    "single contributor clinical assessment": "single_expert",
}

LICENSES = {
    "CC-BY": ("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/"),
    "CC-BY-NC": ("CC BY-NC 4.0", "https://creativecommons.org/licenses/by-nc/4.0/"),
    "CC-0": ("CC0 1.0", "https://creativecommons.org/publicdomain/zero/1.0/"),
}

FITZPATRICK = {"I": "1", "II": "2", "III": "3", "IV": "4", "V": "5", "VI": "6"}


class UnknownDiagnosis(ValueError):
    """An ISIC diagnosis that the mapping does not cover."""


def common_label(clinical: dict) -> str:
    """The common label of one ISIC record, from its deepest known diagnosis level."""
    if clinical.get("diagnosis_3") in DIAGNOSIS_3:
        return DIAGNOSIS_3[clinical["diagnosis_3"]]
    if clinical.get("diagnosis_3") is None and clinical.get("diagnosis_2") in DIAGNOSIS_2:
        return DIAGNOSIS_2[clinical["diagnosis_2"]]
    if clinical.get("diagnosis_3") is None and clinical.get("diagnosis_1") in DIAGNOSIS_1:
        # "Benign - Other" or no finer level: only the malignancy is known.
        if clinical.get("diagnosis_2") in (None, "Benign - Other"):
            return DIAGNOSIS_1[clinical["diagnosis_1"]]
    path = " > ".join(clinical.get(f"diagnosis_{i}") or "-" for i in range(1, 6))
    raise UnknownDiagnosis(f"No common label for the ISIC diagnosis {path!r}")


def _modality(key: str, image_type: str) -> str:
    if key == "pad_ufes_20":
        return "smartphone"
    return "dermoscopic" if image_type == "dermoscopic" else "clinical"


def convert(key: str, records: list[dict]) -> pd.DataFrame:
    """Convert the manifest of one collection to the common registry format."""
    collection = COLLECTIONS[key]
    centre, country = ORIGIN[key]
    rows = []
    for record in records:
        clinical = record["metadata"].get("clinical", {})
        acquisition = record["metadata"].get("acquisition", {})
        isic_id = record["isic_id"]
        uid = f"{key}/{isic_id}"
        diagnosis = common_label(clinical)
        licence, licence_url = LICENSES[record["copyright_license"]]
        fitzpatrick = FITZPATRICK.get(clinical.get("fitzpatrick_skin_type"))
        rows.append(
            {
                "uid": uid,
                "source": key,
                "image_id": isic_id,
                "file": f"raw/{key}/{IMAGE_FOLDER}/{isic_id}.jpg",
                "modality": _modality(key, acquisition.get("image_type", "")),
                "diagnosis": diagnosis,
                "diagnosis_original": " > ".join(
                    clinical[f"diagnosis_{i}"]
                    for i in range(1, 6)
                    if clinical.get(f"diagnosis_{i}")
                ),
                "malignant": diagnosis in registry.MALIGNANT,
                "label_source": LABEL_SOURCE.get(clinical.get("diagnosis_confirm_type"), "unknown"),
                # Without a lesion ID each image counts as its own lesion.
                "lesion_id": clinical.get("lesion_id") or uid,
                "patient_id": clinical.get("patient_id"),
                "centre": centre,
                "country": country,
                "age": clinical.get("age_approx"),
                "sex": clinical.get("sex")
                if clinical.get("sex") in ("female", "male")
                else "unknown",
                "site": clinical.get("anatom_site_1") or clinical.get("anatom_site_special"),
                "fitzpatrick": fitzpatrick,
                "fitzpatrick_method": "unknown" if fitzpatrick else None,
                "license": licence,
                "license_url": licence_url,
                "source_doi": collection.doi,
            }
        )
    out = registry.empty_frame(0)
    frame = pd.DataFrame(rows)
    return pd.concat([out, frame], ignore_index=True)[list(registry.COLUMNS)]


def malignancy_disagreements(records: list[dict]) -> pd.DataFrame:
    """Images where our malignant flag differs from ISIC's diagnosis_1."""
    table = []
    for record in records:
        clinical = record["metadata"].get("clinical", {})
        ours = common_label(clinical) in registry.MALIGNANT
        theirs = clinical.get("diagnosis_1")
        if (theirs == "Malignant") != ours:
            table.append({"isic": theirs, "diagnosis": common_label(clinical), "malignant": ours})
    if not table:
        return pd.DataFrame(columns=["isic", "diagnosis", "malignant", "images"])
    return pd.DataFrame(table).value_counts().rename("images").reset_index()


def build_registry(key: str, check_files: bool = True) -> Path:
    """Convert the saved manifest of one collection and save its registry."""
    frame = convert(key, load_manifest(key))
    registry.validate(frame, check_files=check_files)
    return registry.save(frame, key)
