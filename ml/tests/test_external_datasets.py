"""Tests for the converters of the external test sets (package P5a): DDI and Derm7pt.

They use small hand-made metadata tables, never the real archives.
"""

import pandas as pd
import pytest

from neo import paths
from neo.data import ddi, derm7pt, registry


def ddi_metadata():
    return pd.DataFrame(
        {
            "DDI_ID": [1, 2, 3, 4, 5],
            "DDI_file": ["000001.png", "000002.png", "000003.png", "000004.png", "000005.png"],
            "skin_tone": [12, 34, 56, 56, 12],
            "malignant": [True, False, True, False, True],
            "disease": [
                "melanoma-in-situ",
                "melanocytic-nevi",
                "mycosis-fungoides",  # not in the map, malignant for DDI
                "verruca-vulgaris",  # not in the map, benign for DDI
                "squamous-cell-carcinoma-in-situ",
            ],
        }
    )


def derm7pt_metadata():
    criteria = {name: "absent" for name in derm7pt.CRITERIA}
    criteria["seven_point_score"] = 0
    cases = [
        ("1", "basal cell carcinoma", "excision", "NEL/NEL025.JPG", "NEL/Nel026.jpg"),
        ("2", "clark nevus", "clinical follow up", "Aal/Aal001.jpg", "Aal/Aal002.jpg"),
        # clinical image missing: the dermoscopic one was put in its place
        ("3", "miscellaneous", "no further examination", "Fhl/Fhl018.jpg", "Fhl/Fhl018.jpg"),
    ]
    return pd.DataFrame(
        [
            {
                "case_num": num,
                "diagnosis": diagnosis,
                "management": management,
                "clinic": clinic,
                "derm": derm,
                "location": "back",
                "sex": "female",
                **criteria,
            }
            for num, diagnosis, management, clinic, derm in cases
        ]
    )


def test_ddi_labels_follow_the_common_vocabulary():
    frame = ddi.convert(ddi_metadata())
    registry.validate(frame)
    assert frame["diagnosis"].tolist() == ["mel", "nv", "other_malignant", "other_benign", "akiec"]
    assert frame["malignant"].tolist() == [True, False, True, False, True]
    assert frame["diagnosis_original"].iloc[2] == "mycosis-fungoides"


def test_ddi_keeps_skin_tone_groups_and_biopsy_labels():
    frame = ddi.convert(ddi_metadata())
    assert frame["fitzpatrick"].tolist() == ["1-2", "3-4", "5-6", "5-6", "1-2"]
    assert (frame["label_source"] == "histology").all()
    assert (frame["modality"] == "clinical").all()
    assert frame["file"].iloc[0] == "raw/ddi/images/000001.png"
    assert frame["lesion_id"].is_unique  # no lesion identifiers in the source


def test_ddi_reports_where_our_malignancy_differs_from_theirs():
    metadata = ddi_metadata()
    metadata.loc[0, "disease"] = "actinic-keratosis"  # akiec: malignant for us
    metadata.loc[0, "malignant"] = False
    table = ddi.malignancy_disagreements(metadata)
    assert table["diagnosis_original"].tolist() == ["actinic-keratosis"]


def test_derm7pt_has_one_row_per_image_and_the_case_as_lesion():
    frame = derm7pt.convert(derm7pt_metadata())
    registry.validate(frame)
    modality = ["clinical", "dermoscopic", "clinical", "dermoscopic", "dermoscopic"]
    assert frame["modality"].tolist() == modality
    assert frame["lesion_id"].tolist()[:2] == ["derm7pt/case1", "derm7pt/case1"]
    assert frame["uid"].iloc[0] == "derm7pt/NEL_NEL025"
    assert frame["file"].iloc[1] == "raw/derm7pt/release_v0/images/NEL/Nel026.jpg"


def test_derm7pt_labels_and_how_they_were_reached():
    frame = derm7pt.convert(derm7pt_metadata())
    assert frame["diagnosis"].tolist() == ["bcc", "bcc", "nv", "nv", "other"]
    assert frame["label_source"].tolist() == [
        "histology",
        "histology",
        "follow_up",
        "follow_up",
        "unknown",
    ]
    assert pd.isna(frame["malignant"].iloc[4])  # 'miscellaneous': malignancy not stated


def test_derm7pt_criteria_line_up_with_the_registry():
    meta = derm7pt_metadata()
    criteria = derm7pt.criteria_table(meta)
    assert criteria["uid"].tolist() == derm7pt.convert(meta)["uid"].tolist()
    assert set(derm7pt.CRITERIA) < set(criteria.columns)


def test_every_source_label_has_a_common_label():
    for label in [*ddi.DIAGNOSIS.values(), *derm7pt.DIAGNOSIS.values()]:
        assert label in registry.DIAGNOSES
    assert set(registry.HAM10000_CLASSES) < set(registry.DIAGNOSES)


def test_malignant_must_agree_with_the_new_labels():
    frame = ddi.convert(ddi_metadata())
    frame.loc[2, "malignant"] = False  # other_malignant marked benign
    with pytest.raises(registry.RegistryError, match="malignant"):
        registry.validate(frame)


def test_loading_all_registries_skips_side_tables(monkeypatch, tmp_path):
    monkeypatch.setenv(paths.ENV_VAR, str(tmp_path))
    registry.save(ddi.convert(ddi_metadata()), "ddi")
    pd.DataFrame({"uid": ["ddi/000001"], "difference": [0.0]}).to_csv(
        paths.subdir("registry") / "ddi_duplicates.csv", index=False
    )
    frame = registry.load()
    assert len(frame) == 5 and frame["fitzpatrick"].iloc[0] == "1-2"
