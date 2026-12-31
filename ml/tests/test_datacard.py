"""Tests for the data card (package P6).

They use two small hand-made registries, never the real data.
"""

import json

import pandas as pd
import pytest

from neo.data import datacard, registry


def small_registry(source, rows):
    """rows: (diagnosis, label_source, fitzpatrick, site, age, patient_id, country)."""
    frame = registry.empty_frame(len(rows))
    for i, (diagnosis, label, photo, site, age, patient, country) in enumerate(rows):
        frame.loc[i, ["uid", "source", "image_id", "file"]] = [
            f"{source}/{i}",
            source,
            str(i),
            f"raw/{source}/{i}.jpg",
        ]
        frame.loc[i, ["modality", "diagnosis", "label_source", "lesion_id"]] = [
            "clinical",
            diagnosis,
            label,
            f"{source}/lesion{i // 2}",
        ]
        frame.loc[i, ["fitzpatrick", "site", "age", "patient_id", "country"]] = [
            photo,
            site,
            age,
            patient,
            country,
        ]
        frame.loc[i, ["license", "source_doi"]] = ["CC BY 4.0", "10.0/test"]
    frame["malignant"] = frame["diagnosis"].isin(registry.MALIGNANT)
    registry.validate(frame)
    return frame


@pytest.fixture
def two_registries():
    first = small_registry(
        "alpha",
        [
            ("mel", "histology", "5-6", "Back", 60, "p1", "US"),
            ("nv", "follow_up", "1", "back", 40, "p1", "US"),
            ("nv", "histology", None, None, None, "p2", "US"),
            ("bcc", "histology", "3", "Face", 70, "p3", "US"),
        ],
    )
    second = small_registry(
        "beta",
        [
            ("nv", "unknown", None, "arm", 30, None, None),
            ("bkl", "unknown", None, "leg", 50, None, None),
        ],
    )
    return pd.concat([first, second], ignore_index=True)


def test_datacard_counts_one_registry(two_registries):
    """Images, lesions, patients, malignant and histology shares of one registry."""
    card = datacard.describe(two_registries[two_registries["source"] == "alpha"])
    assert card["source"] == "alpha"
    assert (card["images"], card["lesions"], card["patients"]) == (4, 2, 3)
    assert card["malignant"] == 2 and card["malignant_share"] == 0.5
    assert card["histology_share"] == 0.75
    assert card["diagnosis"] == {"nv": 2, "mel": 1, "bcc": 1}


def test_datacard_counts_missing_values_as_unknown(two_registries):
    """Phototypes, sites and ages that the source does not give are counted, never guessed."""
    card = datacard.describe(two_registries[two_registries["source"] == "alpha"])
    assert card["fitzpatrick"] == {"1": 1, "3": 1, "5-6": 1, "unknown": 1}  # phototype order
    assert card["phototype_share"] == 0.75
    assert card["site"] == {"back": 2, "face": 1, "unknown": 1}  # "Back" and "back" are one site
    assert card["age"] == {"median": 60.0, "min": 40.0, "max": 70.0, "missing": 1}
    beta = datacard.describe(two_registries[two_registries["source"] == "beta"])
    assert beta["patients"] is None  # no patient identifier at all
    assert beta["country"] == {"unknown": 2}


def test_datacard_groups_rare_sites():
    """Beyond the most common sites the rest is summed as 'other sites', unknown stays last."""
    sites = pd.Series(["a"] * 3 + ["b"] * 2 + ["c", "d", None])
    assert datacard.site_counts(sites, top=2) == {"a": 3, "b": 2, "other sites": 2, "unknown": 1}


def test_datacard_refuses_mixed_registries(two_registries):
    """describe() works on one registry at a time; build() splits them by source."""
    with pytest.raises(ValueError, match="one registry"):
        datacard.describe(two_registries)
    cards = datacard.build(two_registries)
    assert [c["source"] for c in cards] == ["alpha", "beta"]  # largest first


def test_datacard_overview_and_files(two_registries, tmp_path, monkeypatch):
    """The overview has one row per registry; the cards are written as JSON and CSV."""
    monkeypatch.setenv("NEO_DATA_DIR", str(tmp_path))
    cards = datacard.build(two_registries)
    table = datacard.overview(cards)
    assert list(table["source"]) == ["alpha", "beta"]
    assert table.loc[0, "malignant_%"] == 50.0 and table.loc[1, "countries"] == "unknown"
    assert pd.isna(table.loc[1, "patients"])
    full, overview = datacard.save(cards)
    assert json.loads(full.read_text())[0]["images"] == 4
    assert len(pd.read_csv(overview)) == 2
