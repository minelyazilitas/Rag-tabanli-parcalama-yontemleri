"""Embedding modelinin çalışacağı cihazı seçer. Ekipte hem Windows (NVIDIA) hem Mac var."""

from __future__ import annotations

VALID_DEVICES = ("cpu", "cuda", "mps")


def pick_device(preferred: str | None = "auto") -> str:
    """auto: NVIDIA ekran kartı varsa cuda, Mac'te (Apple Silicon) mps, ikisi de yoksa cpu."""
    if preferred and preferred != "auto":
        if preferred.split(":")[0] not in VALID_DEVICES:
            raise ValueError(f"Bilinmeyen cihaz: {preferred!r}. Geçerli: auto, {', '.join(VALID_DEVICES)}")
        return preferred
    try:
        import torch
    except ImportError:
        return "cpu"
    if torch.cuda.is_available():
        return "cuda"
    mps = getattr(torch.backends, "mps", None)
    if mps is not None and mps.is_available():
        return "mps"
    return "cpu"
