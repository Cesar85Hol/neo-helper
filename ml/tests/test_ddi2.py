"""Tests for the DDI-2 converter (package P5d).

They use a small hand-made spreadsheet, never the real archive.
"""

import base64
import hashlib

import pandas as pd
import pytest

from neo.data import ddi2, registry
from neo.data.cli import REGISTRY_BUILDERS


def ddi2_metadata():
    rows = [
        # photo_id, patient, general, detailed, benign_malignant, fitzpatrick, sex, described
        ("111", 1, "Benign nevus", "Compound nevus", "benign", "3", "Female", None),
        (
            "222",
            1,
            "Squamous cell carcinoma",
            "Squamous cell carcinoma, in-situ",
            "malignant",
            "3, 4",
            "Female",
            None,
        ),
        (
            "333_cropped",
            2,
            "Squamous cell carcinoma",
            "Invasive squamous cell carcinoma",
            "malignant",
            "4",
            "Male",
            "Japanese",
        ),
        (
            "444",
            3,
            "Actinic keratosis",
            "Hypertrophic actinic keratosis",
            "benign",
            "2",
            "Male",
            None,
        ),
        ("555", 4, "Verruca", "Verruca vulgaris", "benign", "5", "Other", "Filipino"),
        ("666", 5, "Kaposi sarcoma", "Kaposi sarcoma", "malignant", "4", "Male", None),
    ]
    columns = [
        "photo_id",
        "deidentified_patient_id",
        "diagnosis_general",
        "diagnosis_detailed",
        "benign_malignant",
        "fitzpatrick_skin_type",
        "sex",
        "self_described_ethnic_background",
    ]
    frame = pd.DataFrame(rows, columns=columns)
    frame["anatomical_site_general"] = "Head and Neck"
    frame["race"] = "Asian"
    return frame


# The archive writes some extensions in capitals and adds '_cropped' to some names.
FILES = ["111.jpg", "222.JPG", "333_cropped.jpg", "444_cropped.jpg", "555.jpg", "666.jpg"]


def test_ddi2_labels_follow_the_common_vocabulary():
    frame = ddi2.convert(ddi2_metadata(), FILES)
    registry.validate(frame)
    assert frame["diagnosis"].tolist() == [
        "nv",
        "akiec",  # squamous cell carcinoma in situ, as in HAM10000 and DDI
        "scc",
        "akiec",  # actinic keratosis counts as akiec, although DDI-2 calls it benign
        "other_benign",
        "other_malignant",
    ]
    assert frame["malignant"].tolist() == [False, True, True, True, False, True]
    assert frame["diagnosis_original"].iloc[1] == "Squamous cell carcinoma, in-situ"


def test_ddi2_finds_the_image_file_of_every_photo():
    frame = ddi2.convert(ddi2_metadata(), FILES)
    assert frame["file"].tolist()[:4] == [
        "raw/ddi2/images/111.jpg",
        "raw/ddi2/images/222.JPG",  # extension in capitals
        "raw/ddi2/images/333_cropped.jpg",
        "raw/ddi2/images/444_cropped.jpg",  # '_cropped' only in the file name
    ]
    with pytest.raises(FileNotFoundError):
        ddi2.convert(ddi2_metadata(), FILES[:-1])


def test_ddi2_converter_fills_the_registry_columns():
    frame = ddi2.convert(ddi2_metadata(), FILES)
    first = frame.iloc[0]
    assert first["uid"] == "ddi2/111"
    assert (first["modality"], first["label_source"]) == ("clinical", "histology")
    assert (first["centre"], first["country"]) == ("stanford", "US")
    assert first["source_doi"] == "10.1016/j.jid.2024.09.018"
    # two photos of one patient share the patient ID, but each photo is its own lesion
    assert frame["patient_id"].iloc[0] == frame["patient_id"].iloc[1] == "ddi2/1"
    assert frame["lesion_id"].iloc[0] != frame["lesion_id"].iloc[1]
    assert frame["fitzpatrick"].tolist()[:2] == ["3", "3-4"]
    assert frame["sex"].tolist()[3:5] == ["male", "unknown"]
    assert frame["ethnicity_self_reported"].tolist()[:3] == ["Asian", "Asian", "Japanese"]


def test_ddi2_stops_on_an_unknown_malignancy_value():
    metadata = ddi2_metadata()
    metadata.loc[0, "benign_malignant"] = "unclear"
    with pytest.raises(ddi2.UnknownMalignancy):
        ddi2.convert(metadata, FILES)


def test_ddi2_md5_check_finds_a_changed_image(tmp_path):
    (tmp_path / "a.jpg").write_bytes(b"first image")
    (tmp_path / "b.jpg").write_bytes(b"second image")
    right = base64.b64encode(hashlib.md5(b"first image").digest()).decode()
    file_list = pd.DataFrame({"file_name": ["a.jpg", "b.jpg"], "md5_hash": [right, right]})
    assert ddi2.check_md5(file_list, tmp_path) == ["b.jpg"]
    assert "ddi2" in REGISTRY_BUILDERS
