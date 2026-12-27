"""Adapters between Person 1 image analysis and the shared listing contract."""

from collections.abc import Mapping
from typing import Any

from person2_fraud_intelligence.src.image_ml_integration import IMAGE_FIELDS, combine_listing_and_image
from person1_image_intelligence.main import analyze_image


def normalize_image_results(value: Mapping[str, Any] | None) -> dict[str, Any]:
    """Return only canonical image fields accepted by the shared Python contract."""
    combined = combine_listing_and_image({}, value)
    return {key: combined[key] for key in IMAGE_FIELDS if key in combined}


__all__ = ["analyze_image", "normalize_image_results"]
