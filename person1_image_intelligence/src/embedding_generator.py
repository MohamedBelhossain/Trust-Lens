"""Create a normalized visual embedding from deterministic image features."""

from __future__ import annotations

import numpy as np

from .feature_extractor import color_histogram
from .image_hashing import perceptual_hash
from .preprocessing import ImageSource


def generate_embedding(source: ImageSource) -> np.ndarray:
    """Combine perceptual bits and color distribution into a unit vector."""
    bits = perceptual_hash(source).astype(np.float32) * 2 - 1
    colors = color_histogram(source).astype(np.float32)
    embedding = np.concatenate((bits.ravel() / np.sqrt(bits.size), colors))
    norm = float(np.linalg.norm(embedding))
    return embedding / norm if norm else embedding
