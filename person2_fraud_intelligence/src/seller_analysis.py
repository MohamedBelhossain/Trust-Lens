"""Interpretable seller behavior indicators, separate from fraud classification."""

from __future__ import annotations

import math
from typing import Any, Mapping


def analyze_seller(seller: Mapping[str, Any] | None) -> dict[str, Any]:
    """Summarize observed seller indicators with a transparent heuristic score.

    A single signal cannot produce HIGH risk. The result describes observed
    listing metadata and heuristics; it does not establish seller intent.
    """
    seller = dict(seller or {})
    points = 0
    indicators: list[str] = []
    facts: dict[str, Any] = {}
    available = 0
    fields = (
        "seller_account_age", "seller_listing_count", "seller_previous_reports",
        "seller_suspicious_listings", "seller_listing_frequency", "inconsistent_seller_information",
    )
    for field in fields:
        value = seller.get(field)
        if value is not None and value != "":
            available += 1
            facts[field] = value

    age = _number(seller.get("seller_account_age"))
    reports = _number(seller.get("seller_previous_reports"))
    active = _number(seller.get("seller_listing_count"))
    suspicious = _number(seller.get("seller_suspicious_listings"))
    frequency = _number(seller.get("seller_listing_frequency"))
    inconsistent = _truthy(seller.get("inconsistent_seller_information"))

    signals = (
        (age is not None and age < 30, 20, "Seller account is newer than 30 days"),
        (reports is not None and reports >= 3, 35, "Multiple previous reports are recorded"),
        (suspicious is not None and suspicious >= 2, 30, "Multiple suspicious listings are recorded"),
        (frequency is not None and frequency >= 10, 20, "Unusually frequent listing activity is recorded"),
        (active is not None and active >= 50, 10, "Seller has a high active listing count"),
        (inconsistent, 25, "Seller information fields are marked inconsistent"),
    )
    for observed, weight, description in signals:
        if observed:
            points += weight
            indicators.append(description)
    score = min(100, points)
    if available == 0:
        level = "UNKNOWN"
    elif score >= 60 and len(indicators) >= 2:
        level = "HIGH"
    elif score >= 25:
        level = "MEDIUM"
    else:
        level = "LOW"
    return {
        "seller_id": seller.get("seller_id"),
        "risk_level": level,
        "risk_score": score,
        "risk_indicators": indicators,
        "observed_facts": facts,
        "data_completeness": round(available / len(fields), 2),
        "assessment_type": "transparent heuristic; not a fraud finding",
    }


def _number(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) and number >= 0 else None


def _truthy(value: Any) -> bool:
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "inconsistent"}
    return value is True or value == 1
