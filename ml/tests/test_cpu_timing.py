"""Tests for the processor-only timings (RQ6). Small fake data, no weights."""

import numpy as np
import pandas as pd
import pytest
import torch
from PIL import Image

from neo import backbones, cpu_timing, probes

CLASSES = np.array(["akiec", "bcc", "bkl", "df", "mel", "nv", "vasc"])


def test_settings_are_read_from_the_heads_table(monkeypatch, tmp_path):
    settings = '{"C": 0.03, "tau": 1}'
    row = {"backbone": "panderm_large", "head": "logistic_la", "settings": settings}
    table = pd.DataFrame([row])
    table.to_csv(tmp_path / "heads_fake_settings.csv", index=False)
    monkeypatch.setattr(cpu_timing, "RESULTS_DIR", tmp_path)
    chosen = cpu_timing.chosen_settings("panderm_large", "logistic_la", "fake")
    assert chosen == {"C": 0.03, "tau": 1}
    with pytest.raises(ValueError, match="neo-heads"):
        cpu_timing.chosen_settings("panderm_large", "mlp", "fake")


def test_backbone_is_timed_in_batches_and_one_case_at_a_time(monkeypatch, tmp_path):
    original = backbones.build
    monkeypatch.setattr(backbones, "build", lambda key: original(key, pretrained=False))
    files = []
    for i in range(4):
        Image.new("RGB", (300, 240), (i * 40, 80, 120)).save(tmp_path / f"{i}.jpg")
        files.append(tmp_path / f"{i}.jpg")
    rows = cpu_timing.time_backbone("resnet50_in1k", files, single=2)
    assert [r["what"] for r in rows] == [
        "seconds per image, batches of 32",
        "seconds for one case (median)",
    ]
    assert all(r["seconds"] > 0 and r["how"] == "measured" for r in rows)


def test_head_timing_trains_and_predicts():
    rng = np.random.default_rng(0)
    diagnosis = np.repeat(CLASSES, 10)
    vectors = rng.normal(size=(len(diagnosis), 8)) + np.searchsorted(CLASSES, diagnosis)[:, None]
    rows = cpu_timing.time_vector_head(
        "fake", "logistic_la", {"C": 1.0, "tau": 1.0}, (vectors, diagnosis), vectors[:5]
    )
    assert rows[0]["images"] == 70 and rows[1]["images"] == 5
    assert all(r["seconds"] >= 0 for r in rows)


def test_attentive_training_is_extrapolated_to_all_epochs_and_networks(monkeypatch):
    clock = iter([0.0, 4.0, 10.0, 10.5])  # 4 s to train 2 epochs, 0.5 s to predict
    monkeypatch.setattr(cpu_timing.time, "perf_counter", lambda: next(clock))
    diagnosis = np.repeat(CLASSES, 2)
    tokens = probes.TokenSet(torch.randn(len(diagnosis), 5, 8, dtype=torch.float16))
    settings = {"queries": 2, "epochs": 30, "learning_rate": 1e-3}
    rows = cpu_timing.time_attentive_head(settings, (tokens, diagnosis), tokens[np.arange(5)], 3)
    assert rows[0]["seconds"] == 4.0 and rows[0]["how"] == "measured"
    assert rows[1]["seconds"] == 4.0 / 2 * 30 * 3 and rows[1]["how"] == "extrapolated"
    assert rows[2]["seconds"] == pytest.approx(0.5 / 5 * 3)
