"""Perceptual hashing helpers implemented with NumPy and Pillow."""

from __future__ import annotations

import numpy as np
from PIL import Image

from .preprocessing import ImageSource, load_image


def perceptual_hash(source: ImageSource, *, hash_size: int = 8, highfreq_factor: int = 4) -> np.ndarray:
    """Return a boolean DCT perceptual hash, robust to modest resizing/color edits."""
    if hash_size < 1 or highfreq_factor < 1:
        raise ValueError("hash_size and highfreq_factor must be positive")
    side = hash_size * highfreq_factor
    pixels = np.asarray(load_image(source).convert("L").resize((side, side), Image.Resampling.LANCZOS), dtype=np.float64)
    # Orthonormal DCT-II; the small fixed matrix is cheaper than a scipy dependency.
    coordinates = np.arange(side)
    basis = np.cos(np.pi * (2 * coordinates[None, :] + 1) * coordinates[:, None] / (2 * side))
    basis[0] *= 1 / np.sqrt(2)
    basis *= np.sqrt(2 / side)
    coefficients = basis @ pixels @ basis.T
    low = coefficients[:hash_size, :hash_size].copy()
    cutoff = np.median(low[1:, 1:])
    return low > cutoff


def hamming_distance(first: np.ndarray, second: np.ndarray) -> int:
    """Count differing hash bits, requiring hashes of equal shape."""
    a, b = np.asarray(first, dtype=bool), np.asarray(second, dtype=bool)
    if a.shape != b.shape:
        raise ValueError("Hashes must have the same shape")
    return int(np.count_nonzero(a != b))


def hash_similarity(first: np.ndarray, second: np.ndarray) -> float:
    """Return perceptual similarity in the inclusive range [0, 1]."""
    a = np.asarray(first, dtype=bool)
    if a.size == 0:
        raise ValueError("Hashes must not be empty")
    return 1.0 - hamming_distance(a, second) / a.size


def hash_to_hex(bits) -> str:
    """Pack a boolean hash into 16 hex characters (64 bits for an 8x8 hash).

    ``bits.astype("uint8").tobytes()`` would give one byte per bit (64 bytes,
    128 hex characters) and silently break every 64-bit comparison, so the bits
    are packed first.
    """
    packed = np.packbits(np.asarray(bits, dtype=bool).astype("uint8"))
    return f"{int.from_bytes(packed.tobytes(), 'big'):016x}"
