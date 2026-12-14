"""PanDerm weights poured into the timm vision transformer.

PanDerm (Yan et al., Nature Medicine 2025) is a ViT-Large with 16-pixel
patches, published as a PyTorch checkpoint on Google Drive together with the
authors' own model code. That code is under CC BY-NC-ND 4.0 ("no
derivatives"), so it is not copied here. Instead the checkpoint is translated
into timm's ``vit_large_patch16_224``, which has the same layers under other
names, with three differences handled below:

1. **Attention bias.** PanDerm keeps a bias for the queries (``q_bias``) and
   one for the values (``v_bias``), none for the keys; timm has one bias for
   all three (``qkv.bias``). The timm bias is ``[q_bias, zeros, v_bias]``.
2. **Layer scale.** Each PanDerm block multiplies its two branches by learned
   factors ``gamma_1`` and ``gamma_2``; in timm they are ``ls1.gamma`` and
   ``ls2.gamma`` (enabled with ``init_values``).
3. **Position embedding.** PanDerm does not learn the positions of the
   patches: it computes them with a fixed sine-cosine formula. If the
   checkpoint does not carry them, they are computed here the same way.

Every weight of the timm model must be found in the checkpoint, otherwise
loading stops: a weight left at random would give wrong vectors that look
normal. The authors' loader does not check this (``strict=False``).
"""

from __future__ import annotations

from pathlib import Path

import torch

TIMM_NAME = "vit_large_patch16_224"
WEIGHTS_NAME = "panderm_ll_data6_checkpoint-499.pth"  # file name chosen by the authors
# Options that make timm's ViT-L/16 match PanDerm: layer scale on, and the
# colour normalisation of ImageNet, which PanDerm was trained with.
TIMM_OPTIONS = {
    "init_values": 0.1,
    "pretrained_cfg_overlay": {
        "mean": (0.485, 0.456, 0.406),
        "std": (0.229, 0.224, 0.225),
    },
}
ENCODER_PREFIX = "encoder."


class CheckpointError(RuntimeError):
    """The checkpoint does not fit the model."""


def sincos_position_embedding(grid: int, dim: int, temperature: float = 10000.0) -> torch.Tensor:
    """Fixed 2D sine-cosine positions for ``grid x grid`` patches plus the class token.

    Returns a tensor of shape (1, 1 + grid * grid, dim); the class token gets zeros.
    """
    if dim % 4:
        raise ValueError("The embedding size must be a multiple of 4.")
    steps = torch.arange(grid, dtype=torch.float32)
    first, second = torch.meshgrid(steps, steps, indexing="ij")
    quarter = dim // 4
    omega = 1.0 / temperature ** (torch.arange(quarter, dtype=torch.float32) / quarter)
    out_first = first.flatten()[:, None] * omega[None, :]
    out_second = second.flatten()[:, None] * omega[None, :]
    patches = torch.cat(
        [out_first.sin(), out_first.cos(), out_second.sin(), out_second.cos()], dim=1
    )
    return torch.cat([torch.zeros(1, dim), patches])[None]


def read_checkpoint(file: Path) -> dict[str, torch.Tensor]:
    """Read the ``.pth`` file in "weights only" mode, which cannot run code."""
    loaded = torch.load(file, map_location="cpu", weights_only=True)
    for wrapper in ("model", "state_dict"):  # some checkpoints nest the weights
        if isinstance(loaded, dict) and isinstance(loaded.get(wrapper), dict):
            loaded = loaded[wrapper]
    return loaded


def to_timm(
    checkpoint: dict[str, torch.Tensor], model: torch.nn.Module
) -> tuple[dict[str, torch.Tensor], list[str]]:
    """Translate PanDerm names to timm names.

    Returns the weights for ``model`` and the checkpoint entries that were not
    used (parts needed only for pre-training). Raises ``CheckpointError`` if a
    weight of the model is missing or has the wrong shape.
    """
    if any(name.startswith(ENCODER_PREFIX) for name in checkpoint):
        encoder = {
            name[len(ENCODER_PREFIX) :]: value
            for name, value in checkpoint.items()
            if name.startswith(ENCODER_PREFIX)
        }
        unused = [name for name in checkpoint if not name.startswith(ENCODER_PREFIX)]
    else:
        encoder, unused = dict(checkpoint), []

    translated: dict[str, torch.Tensor] = {}
    for name, value in encoder.items():
        if name.endswith(".attn.q_bias"):
            stem = name[: -len("q_bias")]
            v_bias = encoder[stem + "v_bias"]
            translated[stem + "qkv.bias"] = torch.cat([value, torch.zeros_like(value), v_bias])
        elif name.endswith(".attn.v_bias"):
            continue  # used together with q_bias above
        elif name.endswith(".gamma_1"):
            translated[name[: -len("gamma_1")] + "ls1.gamma"] = value
        elif name.endswith(".gamma_2"):
            translated[name[: -len("gamma_2")] + "ls2.gamma"] = value
        else:
            translated[name] = value

    expected = model.state_dict()
    if "pos_embed" not in translated:
        grid = model.patch_embed.grid_size[0]
        translated["pos_embed"] = sincos_position_embedding(grid, expected["pos_embed"].shape[-1])

    missing = [name for name in expected if name not in translated]
    wrong = [
        f"{name}: {tuple(translated[name].shape)} instead of {tuple(value.shape)}"
        for name, value in expected.items()
        if name in translated and translated[name].shape != value.shape
    ]
    if missing or wrong:
        raise CheckpointError(
            "The PanDerm checkpoint does not fit the model. "
            f"Missing: {missing[:10]}{' ...' if len(missing) > 10 else ''}. "
            f"Wrong shape: {wrong[:10]}"
        )
    unused += [name for name in translated if name not in expected]
    weights = {name: translated[name] for name in expected}
    return weights, sorted(unused)


def load_into(model: torch.nn.Module, file: Path) -> list[str]:
    """Load the PanDerm checkpoint into a timm ViT-L/16; returns the unused entries."""
    weights, unused = to_timm(read_checkpoint(file), model)
    model.load_state_dict(weights, strict=True)
    return unused
