"""Adapter for Person 1's completed image analysis outputs."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

IMAGE_FIELDS = (
    "image_similarity_score",
    "image_reuse_detected",
    "number_of_similar_images",
    "similarity_threshold_result",
)


def combine_listing_and_image(
    listing_data: Mapping[str, Any], image_analysis: Mapping[str, Any] | None = None
) -> dict[str, Any]:
    """Merge listing fields with Person 1 outputs; absent image results stay missing."""
    if not isinstance(listing_data, Mapping):
        raise TypeError("listing_data must be a mapping")
    combined = dict(listing_data)
    image = dict(image_analysis or {})
    # Accept a small set of equivalent names from image services.
    aliases = {
        "image_similarity_score": ("image_similarity_score", "similarity_score"),
        "image_reuse_detected": ("image_reuse_detected", "reuse_detected"),
        "number_of_similar_images": ("number_of_similar_images", "similar_image_count"),
        "similarity_threshold_result": ("similarity_threshold_result", "threshold_result"),
    }
    for target, options in aliases.items():
        value = next((image[key] for key in options if key in image), combined.get(target))
        if value is not None:
            combined[target] = value
    return combined
