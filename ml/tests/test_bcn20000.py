"""Tests for the BCN20000 converter (package P5c).

They use a small hand-made metadata table, never the real archive.
"""

import pandas as pd
import pytest

from neo.data import bcn20000, registry
from neo.data.cli import REGISTRY_BUILDERS
from neo.data.sources import SOURCES


def bcn_metadata(diagnoses=("MEL", "NV", "AK", "SCC", "VASC")):
    n = len(diagnoses)
    return pd.DataFrame(
        {
            "bcn_filename": [f"BCN_{i:010d}.jpg" for i in range(n)],
            "age_approx": [55.0, 40.0, None, 70.0, 30.0][:n],
            "anatom_site_general": ["anterior torso", "head/neck", None, "palms/soles", "oral"][:n],
            "diagnosis": list(diagnoses),
            "lesion_id": ["BCN_0000001", "BCN_0000001", "BCN_0000002", "BCN_0000003", "BCN_4"][:n],
            "capture_date": ["2012-05-16"] * n,
            "sex": ["male", "female", None, "male", "female"][:n],
            "split": ["train"] * n,
        }
    )


def test_bcn20000_labels_follow_the_common_vocabulary():
    frame = bcn20000.convert(bcn_metadata())
    registry.validate(frame)
    assert frame["diagnosis"].tolist() == ["mel", "nv", "akiec", "scc", "vasc"]
    assert frame["diagnosis_original"].tolist() == ["MEL", "NV", "AK", "SCC", "VASC"]
    assert frame["malignant"].tolist() == [True, False, True, True, False]


def test_bcn20000_converter_fills_the_registry_columns():
    frame = bcn20000.convert(bcn_metadata())
    first = frame.iloc[0]
    assert first["uid"] == "bcn20000/BCN_0000000000"
    assert first["file"] == "raw/bcn20000/bcn_20k_train/BCN_0000000000.jpg"
    assert first["modality"] == "dermoscopic"
    assert (first["centre"], first["country"]) == ("hospital_clinic_barcelona", "ES")
    assert first["license"] == "CC BY 4.0"
    # two images of the same lesion keep the same lesion ID
    assert frame["lesion_id"].iloc[0] == frame["lesion_id"].iloc[1]
    assert frame["sex"].tolist() == ["male", "female", "unknown", "male", "female"]


def test_only_bcn20000_malignancies_count_as_histology():
    frame = bcn20000.convert(bcn_metadata())
    assert frame["label_source"].tolist() == [
        "histology",
        "unknown",
        "unknown",
        "histology",
        "unknown",
    ]


def test_bcn20000_stops_on_an_unknown_or_missing_class():
    with pytest.raises(bcn20000.UnknownDiagnosis):
        bcn20000.convert(bcn_metadata(("MEL", "OOD")))
    with pytest.raises(bcn20000.UnknownDiagnosis):
        bcn20000.convert(bcn_metadata(("MEL", None)))


def test_bcn20000_downloads_only_the_labelled_part_by_default():
    source = SOURCES["bcn20000"]
    assert source.license == "CC BY 4.0"
    core = {f.name for f in source.select()}
    assert core == {"bcn_20k_train.csv", "bcn_20k_test.csv", "BCN_20k_train.zip"}
    assert [f.name for f in source.select(["test"])] == ["BCN_20k_test.zip"]
    assert "bcn20000" in REGISTRY_BUILDERS
