"""Tests for the converter of the official ISIC 2018 Task 3 test set (package M3-P1)."""

import pandas as pd
import pytest

from neo.data import isic2018_test, registry
from neo.data.cli import REGISTRY_BUILDERS


def labels(diagnoses=("nv", "mel", "nv")):
    n = len(diagnoses)
    return pd.DataFrame(
        {
            "lesion_id": [f"HAMTEST_{i}" for i in range(n)],
            "image_id": ["ISIC_0034524", "ISIC_0034525", "ISIC_0035068"][:n],
            "dx": list(diagnoses),
            "dx_type": ["follow_up", "histo", "histo"][:n],
            "age": [40.0, 70.0, None][:n],
            "sex": ["female", "male", None][:n],
            "localization": ["back", "abdomen", None][:n],
            "dataset": ["vidir_molemax", "external", None][:n],
        }
    )


def test_labels_become_a_valid_registry_of_their_own():
    frame = isic2018_test.convert(labels())
    registry.validate(frame)
    assert frame["uid"].tolist() == ["isic2018_test/ISIC_0034524", "isic2018_test/ISIC_0034525"]
    assert set(frame["source"]) == {"isic2018_test"}
    assert frame["malignant"].tolist() == [False, True]
    assert frame["file"].str.startswith("raw/isic2018_test/").all()
    assert pd.isna(frame.loc[1, "country"])  # 'external' does not say where


def test_the_label_without_an_image_is_left_out():
    assert "ISIC_0035068" not in isic2018_test.convert(labels())["image_id"].tolist()


def test_an_unknown_class_stops_the_conversion():
    with pytest.raises(registry.RegistryError):
        isic2018_test.convert(labels(("nv", "scc")))


def test_the_command_line_knows_the_registry():
    assert isic2018_test.KEY in REGISTRY_BUILDERS
