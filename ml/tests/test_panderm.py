"""Tests for the translation of PanDerm checkpoints into timm.

A small timm ViT (ViT-Tiny, same block design as ViT-L) is turned into a fake
PanDerm checkpoint by the reverse translation; reading it back must give the
same weights. The last test uses the real checkpoint when it is on disk.
"""

import pytest
import timm
import torch

from neo import backbones, panderm


@pytest.fixture(scope="module")
def tiny():
    torch.manual_seed(0)
    return timm.create_model("vit_tiny_patch16_224", num_classes=0, init_values=0.1).eval()


def as_panderm(model, with_pos_embed=True):
    """Write a timm ViT with PanDerm's names, plus parts used only in pre-training."""
    checkpoint = {}
    for name, value in model.state_dict().items():
        if name.endswith("qkv.bias"):
            q, k, v = value.chunk(3)
            stem = name[: -len("qkv.bias")]
            checkpoint[f"encoder.{stem}q_bias"] = q
            checkpoint[f"encoder.{stem}v_bias"] = v
        elif name.endswith("ls1.gamma"):
            checkpoint["encoder." + name.replace("ls1.gamma", "gamma_1")] = value
        elif name.endswith("ls2.gamma"):
            checkpoint["encoder." + name.replace("ls2.gamma", "gamma_2")] = value
        elif name == "pos_embed" and not with_pos_embed:
            continue
        else:
            checkpoint["encoder." + name] = value
    checkpoint["decoder.weight"] = torch.zeros(3)
    checkpoint["mask_token"] = torch.zeros(1, 1, 192)
    return checkpoint


def zero_key_bias(model):
    """PanDerm has no key bias: the copy we compare against must have it at zero."""
    weights = {k: v.clone() for k, v in model.state_dict().items()}
    for name, value in weights.items():
        if name.endswith("qkv.bias"):
            value[value.shape[0] // 3 : 2 * value.shape[0] // 3] = 0
    return weights


def test_translation_gives_back_the_same_weights(tiny):
    weights, unused = panderm.to_timm(as_panderm(tiny), tiny)
    reference = zero_key_bias(tiny)
    assert weights.keys() == reference.keys()
    assert all(torch.equal(weights[name], reference[name]) for name in reference)
    assert unused == ["decoder.weight", "mask_token"]


def test_attention_bias_is_query_zeros_value(tiny):
    checkpoint = as_panderm(tiny)
    weights, _ = panderm.to_timm(checkpoint, tiny)
    bias = weights["blocks.0.attn.qkv.bias"]
    q, k, v = bias.chunk(3)
    assert torch.equal(q, checkpoint["encoder.blocks.0.attn.q_bias"])
    assert not k.any()
    assert torch.equal(v, checkpoint["encoder.blocks.0.attn.v_bias"])


def test_missing_weight_stops_loading(tiny):
    checkpoint = as_panderm(tiny)
    del checkpoint["encoder.blocks.3.mlp.fc1.weight"]
    with pytest.raises(panderm.CheckpointError, match="blocks.3.mlp.fc1.weight"):
        panderm.to_timm(checkpoint, tiny)


def test_wrong_shape_stops_loading(tiny):
    checkpoint = as_panderm(tiny)
    checkpoint["encoder.norm.weight"] = torch.ones(10)
    with pytest.raises(panderm.CheckpointError, match="norm.weight"):
        panderm.to_timm(checkpoint, tiny)


def test_sincos_positions_have_the_right_shape():
    positions = panderm.sincos_position_embedding(14, 1024)
    assert positions.shape == (1, 197, 1024)
    assert not positions[0, 0].any()  # the class token has no position
    assert positions.abs().max() <= 1
    # Every patch gets a different position.
    assert torch.unique(positions[0, 1:], dim=0).shape[0] == 196
    with pytest.raises(ValueError):
        panderm.sincos_position_embedding(14, 1022)


def test_missing_positions_are_computed(tiny):
    weights, _ = panderm.to_timm(as_panderm(tiny, with_pos_embed=False), tiny)
    assert torch.equal(weights["pos_embed"], panderm.sincos_position_embedding(14, 192))


def test_real_checkpoint_positions_are_the_sincos_formula():
    file = backbones.weights_file("panderm_large")
    if not file.is_file():
        pytest.skip("PanDerm weights not downloaded")
    checkpoint = panderm.read_checkpoint(file)
    expected = panderm.sincos_position_embedding(14, 1024)
    assert torch.allclose(checkpoint["encoder.pos_embed"], expected, atol=1e-6)
