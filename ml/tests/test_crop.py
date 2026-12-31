"""Tests for the crop around the lesion (package M3-P1)."""

import zipfile

import numpy as np
import pytest
from PIL import Image

from neo import crop


def test_box_is_square_and_contains_the_lesion():
    mask = np.zeros((450, 600), dtype=bool)
    mask[100:200, 300:350] = True
    left, top, right, bottom = crop.lesion_box(mask, margin=0.2)
    assert right - left == bottom - top == 140  # 100 + 20 on each side
    assert left <= 300 and right >= 350 and top <= 100 and bottom >= 200


def test_box_stays_inside_the_image():
    mask = np.zeros((450, 600), dtype=bool)
    mask[0:50, 560:600] = True  # in a corner
    left, top, right, bottom = crop.lesion_box(mask)
    assert (left, top) >= (0, 0) and right <= 600 and bottom <= 450
    mask[:] = True  # the lesion fills the image
    left, top, right, bottom = crop.lesion_box(mask)
    assert right - left == bottom - top == 450


def test_empty_mask_gives_the_centred_square():
    assert crop.lesion_box(np.zeros((450, 600), dtype=bool)) == (75, 0, 525, 450)


def test_boxes_are_read_from_the_archive_and_a_missing_mask_stops(tmp_path):
    pixels = np.zeros((40, 60), dtype="uint8")
    pixels[10:20, 10:20] = 255
    Image.fromarray(pixels).save(tmp_path / "a.png")
    archive = tmp_path / "masks.zip"
    with zipfile.ZipFile(archive, "w") as out:
        out.write(tmp_path / "a.png", "folder/ISIC_1_segmentation.png")
    assert crop.read_boxes(archive, ["ISIC_1"]) == [(8, 8, 22, 22)]
    with pytest.raises(FileNotFoundError):
        crop.read_boxes(archive, ["ISIC_1", "ISIC_2"])
