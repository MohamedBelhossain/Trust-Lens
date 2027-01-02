"""Tile-level perceptual hashing: matching that survives a crop.

A whole-image DCT hash describes the composition of the frame, so cropping the
frame changes the hash completely. A grid of overlapping tiles describes local
regions instead: a crop of a photo still contains several of the original tiles,
so the best tile pair stays close even when the whole-image hash does not.
"""

from __future__ import annotations

from typing import Sequence

import numpy as np
from PIL import Image

from .image_hashing import hamming_distance, hash_to_hex, perceptual_hash
from .preprocessing import ImageSource, load_image

#: Overlapping grid: (fraction of the image covered by a tile, number of steps per axis).
GRID = (0.55, 3)


def tile_hashes(source: ImageSource, *, grid: tuple[float, int] = GRID) -> list[str]:
    """Return one perceptual hash per overlapping tile, in reading order."""
    fraction, steps = grid
    image = load_image(source).convert("RGB")
    width, height = image.size
    tile_width, tile_height = int(width * fraction), int(height * fraction)
    if tile_width < 16 or tile_height < 16:
        return [hash_to_hex(perceptual_hash(image))]
    hashes: list[str] = []
    for row in range(steps):
        for column in range(steps):
            left = int((width - tile_width) * column / max(steps - 1, 1))
            top = int((height - tile_height) * row / max(steps - 1, 1))
            tile = image.crop((left, top, left + tile_width, top + tile_height))
            hashes.append(hash_to_hex(perceptual_hash(tile)))
    return hashes


def _bits(value: str) -> np.ndarray:
    return np.unpackbits(np.frombuffer(int(value, 16).to_bytes(8, "big"), dtype=np.uint8))


def best_tile_distance(query_tiles: Sequence[str], reference_tiles: Sequence[str]) -> int:
    """Smallest Hamming distance between any query tile and any reference tile."""
    if not query_tiles or not reference_tiles:
        return 64
    query = np.stack([_bits(value) for value in query_tiles])
    reference = np.stack([_bits(value) for value in reference_tiles])
    # Pairwise bit differences, then the minimum over both axes.
    differences = query[:, None, :] != reference[None, :, :]
    return int(differences.sum(axis=2).min())


def tile_distance_matrix(query_tiles: Sequence[str], catalog_tiles: Sequence[Sequence[str]]) -> np.ndarray:
    """Best tile distance between one query and every catalogue entry, vectorised."""
    if not query_tiles:
        return np.full(len(catalog_tiles), 64, dtype=np.int16)
    query = np.stack([_bits(value) for value in query_tiles]).astype(np.uint8)
    distances = np.full(len(catalog_tiles), 64, dtype=np.int16)
    for index, reference in enumerate(catalog_tiles):
        if not reference:
            continue
        reference_bits = np.stack([_bits(value) for value in reference]).astype(np.uint8)
        distances[index] = int((query[:, None, :] != reference_bits[None, :, :]).sum(axis=2).min())
    return distances
