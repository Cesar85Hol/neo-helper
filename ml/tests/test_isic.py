"""Tests for the ISIC Archive collections (package P5b): pins, download checks, converter.

They use small hand-made API records, never the network or the real images.
"""

import pytest

from neo import paths
from neo.data import cli, isic, registry


def record(
    isic_id, size=100, host=isic.IMAGE_HOST, licence="CC-BY", image_type="dermoscopic", **clinical
):
    return {
        "isic_id": isic_id,
        "copyright_license": licence,
        "files": {"full": {"url": f"https://{host}/images/{isic_id}.jpg", "size": size}},
        "metadata": {"acquisition": {"image_type": image_type}, "clinical": clinical},
    }


def pinned(records):
    """A collection pinned on exactly these records."""
    return isic.Collection(
        "hiba",
        175,
        "test",
        "10.0/test",
        "CC BY",
        len(records),
        sum(r["files"]["full"]["size"] for r in records),
        isic.manifest_digest(records),
    )


def test_isic_labels_use_the_deepest_known_diagnosis():
    assert isic.common_label({"diagnosis_1": "Benign", "diagnosis_3": "Nevus"}) == "nv"
    assert (
        isic.common_label(
            {"diagnosis_1": "Malignant", "diagnosis_3": "Squamous cell carcinoma in situ"}
        )
        == "akiec"
    )
    assert (
        isic.common_label(
            {"diagnosis_1": "Benign", "diagnosis_2": "Benign soft tissue proliferations - Vascular"}
        )
        == "vasc"
    )
    assert isic.common_label({"diagnosis_1": "Benign", "diagnosis_2": "Benign - Other"}) == (
        "other_benign"
    )
    assert isic.common_label({"diagnosis_1": "Malignant"}) == "other_malignant"
    with pytest.raises(isic.UnknownDiagnosis):
        isic.common_label({"diagnosis_1": "Benign", "diagnosis_3": "Never seen before"})


def test_isic_converter_fills_the_registry_columns():
    records = [
        record(
            "ISIC_1",
            diagnosis_1="Malignant",
            diagnosis_3="Melanoma, NOS",
            diagnosis_confirm_type="histopathology",
            lesion_id="IL_1",
            patient_id="IP_1",
            fitzpatrick_skin_type="III",
            sex="female",
            age_approx=55,
        ),
        record(
            "ISIC_2",
            licence="CC-BY-NC",
            image_type="clinical: overview",
            diagnosis_1="Benign",
            diagnosis_3="Nevus",
            lesion_id="IL_1",
            patient_id="IP_1",
        ),
        record("ISIC_3", diagnosis_1="Benign", diagnosis_3="Seborrheic keratosis"),
    ]
    frame = isic.convert("hiba", records)
    registry.validate(frame)
    assert list(frame["modality"]) == ["dermoscopic", "clinical", "dermoscopic"]
    assert list(frame["diagnosis"]) == ["mel", "nv", "bkl"]
    assert list(frame["malignant"]) == [True, False, False]
    assert list(frame["label_source"]) == ["histology", "unknown", "unknown"]
    assert frame.loc[0, "fitzpatrick"] == "3" and frame.loc[0, "sex"] == "female"
    assert frame.loc[1, "license"] == "CC BY-NC 4.0"
    assert frame.loc[0, "file"] == "raw/hiba/images/ISIC_1.jpg"
    assert frame.loc[0, "diagnosis_original"] == "Malignant > Melanoma, NOS"


def test_isic_keeps_lesion_and_patient_ids_and_falls_back_to_the_image():
    records = [
        record("ISIC_1", diagnosis_1="Benign", diagnosis_3="Nevus", patient_id="IP_9"),
        record("ISIC_2", diagnosis_1="Benign", diagnosis_3="Nevus"),
    ]
    frame = isic.convert("derm12345", records)
    assert list(frame["lesion_id"]) == ["derm12345/ISIC_1", "derm12345/ISIC_2"]
    assert frame.loc[0, "patient_id"] == "IP_9"
    assert frame["patient_id"].isna().iloc[1]


def test_pad_ufes_images_are_smartphone_photos():
    frame = isic.convert(
        "pad_ufes_20",
        [
            record(
                "ISIC_1",
                image_type="clinical: close-up",
                diagnosis_1="Malignant",
                diagnosis_3="Basal cell carcinoma",
                diagnosis_confirm_type="single image expert consensus",
            )
        ],
    )
    assert frame.loc[0, "modality"] == "smartphone"
    assert frame.loc[0, "label_source"] == "consensus"
    assert frame.loc[0, "country"] == "BR"


def test_isic_reports_where_our_malignancy_differs_from_theirs():
    records = [
        record("ISIC_1", diagnosis_1="Indeterminate", diagnosis_3="Solar or actinic keratosis"),
        record("ISIC_2", diagnosis_1="Benign", diagnosis_3="Nevus"),
    ]
    table = isic.malignancy_disagreements(records)
    assert table.to_dict("records") == [
        {"isic": "Indeterminate", "diagnosis": "akiec", "malignant": True, "images": 1}
    ]


def test_manifest_must_match_the_pin_and_the_image_host():
    records = [record("ISIC_1"), record("ISIC_2", size=200)]
    isic.check_manifest(pinned(records), records)
    with pytest.raises(isic.ManifestChanged, match="changed"):
        isic.check_manifest(pinned(records), [*records, record("ISIC_3")])
    foreign = [record("ISIC_1"), record("ISIC_2", size=200, host="example.org")]
    with pytest.raises(isic.ManifestChanged, match="unexpected host"):
        isic.check_manifest(pinned(foreign), foreign)


def test_only_images_with_the_wrong_size_are_downloaded_again(monkeypatch, tmp_path):
    monkeypatch.setenv(paths.ENV_VAR, str(tmp_path))
    records = [record("ISIC_1", size=3), record("ISIC_2", size=3), record("ISIC_3", size=3)]
    folder = isic.folder("hiba") / isic.IMAGE_FOLDER
    folder.mkdir(parents=True)
    (folder / "ISIC_1.jpg").write_bytes(b"abc")  # complete
    (folder / "ISIC_2.jpg").write_bytes(b"ab")  # truncated
    assert [r["isic_id"] for r in isic.missing("hiba", records)] == ["ISIC_2", "ISIC_3"]


def test_every_isic_collection_has_an_origin_and_a_registry_builder():
    assert set(isic.ORIGIN) == set(isic.COLLECTIONS)
    assert set(isic.COLLECTIONS) <= set(cli.REGISTRY_BUILDERS)
    for collection in isic.COLLECTIONS.values():
        assert len(collection.digest) == 64 and collection.images > 0 and collection.doi


def test_licence_blocks_added_by_isic_are_not_counted_in_the_size():
    xmp = b"http://ns.adobe.com/xap/1.0/\x00<x:xmpmeta/>"
    iptc = b"Photoshop 3.0\x008BIM"
    jfif = b"JFIF\x00\x01\x01"

    def block(marker, payload):
        return bytes([0xFF, marker]) + (len(payload) + 2).to_bytes(2, "big") + payload

    original = b"\xff\xd8" + block(0xE0, jfif) + b"\xff\xda" + b"pixels"
    served = b"\xff\xd8" + block(0xE0, jfif) + block(0xE1, xmp) + block(0xED, iptc)
    served += b"\xff\xda" + b"pixels"
    assert isic.registered_size(served, len(served)) == len(original)
    assert isic.registered_size(original, len(original)) == len(original)
