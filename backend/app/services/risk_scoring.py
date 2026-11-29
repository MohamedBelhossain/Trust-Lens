"""Risk-score service facade; scoring logic remains in the Person 2 risk engine."""

from collections.abc import Mapping
from typing import Any

from person2_fraud_intelligence.src.risk_engine import RiskEngine


def generate_unified_risk_report(
    listing: Mapping[str, Any],
    image_analysis: Mapping[str, Any] | None = None,
    *,
    fraud_classifier: Any = None,
    price_detector: Any = None,
    seller: Mapping[str, Any] | None = None,
    weights: Mapping[str, float] | None = None,
) -> dict[str, Any]:
    """Delegate unified scoring to the standalone ML module."""
    return RiskEngine(weights=weights).analyze_listing(
        listing,
        image_analysis,
        fraud_classifier=fraud_classifier,
        price_detector=price_detector,
        seller_data=seller,
    )
