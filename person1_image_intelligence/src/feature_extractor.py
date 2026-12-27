"""Compact visual feature extraction for image matching."""

from __future__ import annotations

import numpy as np

from ..config import COLOR_HISTOGRAM_BINS
from .image_hashing import perceptual_hash
from .preprocessing import ImageSource, load_image


def color_histogram(source: ImageSource, *, bins: int = COLOR_HISTOGRAM_BINS) -> np.ndarray:
    """Return a normalized per-channel RGB histogram."""
    if bins < 1:
        raise ValueError("bins must be positive")
    pixels = np.asarray(load_image(source), dtype=np.uint8)
    histograms = [np.histogram(pixels[:, :, channel], bins=bins, range=(0, 256))[0] for channel in range(3)]
    values = np.concatenate(histograms).astype(np.float64)
    total = values.sum()
    return values / total if total else values


def extract_features(source: ImageSource) -> dict[str, np.ndarray]:
    """Extract deterministic features without downloading or loading a model."""
    return {"perceptual_hash": perceptual_hash(source), "color_histogram": color_histogram(source)}
