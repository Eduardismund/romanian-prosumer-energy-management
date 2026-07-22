"""Torch load shim for SB3 + torch >= 2.6, applied once on import."""
from __future__ import annotations

import io

import torch

if not getattr(torch.load, "_app_patched", False):
    _orig_torch_load = torch.load

    def _patched_torch_load(f, *args, **kwargs):
        if hasattr(f, "read") and not isinstance(f, io.BytesIO):
            f = io.BytesIO(f.read())
        kwargs.setdefault("weights_only", False)
        return _orig_torch_load(f, *args, **kwargs)

    _patched_torch_load._app_patched = True
    torch.load = _patched_torch_load

from stable_baselines3 import PPO

__all__ = ["PPO"]
