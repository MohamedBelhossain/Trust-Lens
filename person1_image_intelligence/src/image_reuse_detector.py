"""High-level image reuse analysis matching the backend's shared result schema."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from ..config import SIMILARITY_THRESHOLD
from .preprocessing import ImageSource
from .similarity_search import search_similar_images


def detect_image_reuse(
    image: ImageSource,
    references: Iterable[ImageSource] = (),
    *,
    threshold: float = SIMILARITY_THRESHOLD,
) -> dict[str, Any]:
    """Compare against caller-supplied references and emit canonical image fields."""
    matches = search_similar_images(image, references, threshold=threshold)
    best = matches[0]["similarity_score"] if matches else 0.0
    reused = any(match["threshold_result"] for match in matches)
    return {
        "image_similarity_score": best,
        "image_reuse_detected": reused,
        "number_of_similar_images": sum(match["threshold_result"] for match in matches),
        "similarity_threshold_result": reused,
        "matches": matches,
        "threshold": threshold,
    }
