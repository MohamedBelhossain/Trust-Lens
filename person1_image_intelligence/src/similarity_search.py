"""Rank a query image against a supplied local reference collection."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
from typing import Any

import numpy as np

from ..config import SIMILARITY_THRESHOLD
from .embedding_generator import generate_embedding
from .image_hashing import hash_similarity, perceptual_hash
from .preprocessing import ImageSource


def cosine_similarity(first: np.ndarray, second: np.ndarray) -> float:
    """Return cosine similarity, mapped to [0, 1]."""
    a, b = np.asarray(first, dtype=float).ravel(), np.asarray(second, dtype=float).ravel()
    if a.shape != b.shape:
        raise ValueError("Embeddings must have the same shape")
    denominator = float(np.linalg.norm(a) * np.linalg.norm(b))
    return 1.0 if denominator == 0 and np.array_equal(a, b) else (0.0 if denominator == 0 else float(np.clip((np.dot(a, b) + 1) / 2, 0, 1)))


def search_similar_images(
    query: ImageSource,
    references: Iterable[ImageSource],
    *,
    threshold: float = SIMILARITY_THRESHOLD,
    limit: int | None = None,
) -> list[dict[str, Any]]:
    """Return references ranked by a blend of pHash and color similarity."""
    if not 0 <= threshold <= 1:
        raise ValueError("threshold must be between 0 and 1")
    query_hash = perceptual_hash(query)
    query_embedding = generate_embedding(query)
    results = []
    for reference in references:
        reference_hash = perceptual_hash(reference)
        embedding_score = cosine_similarity(query_embedding, generate_embedding(reference))
        hash_score = hash_similarity(query_hash, reference_hash)
        score = 0.8 * hash_score + 0.2 * embedding_score
        results.append({"reference": str(reference) if isinstance(reference, (str, Path)) else "uploaded image", "similarity_score": round(float(score), 6), "threshold_result": bool(score >= threshold)})
    results.sort(key=lambda result: result["similarity_score"], reverse=True)
    return results[:max(0, limit)] if limit is not None else results
