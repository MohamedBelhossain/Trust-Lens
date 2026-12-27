"""Offline URL risk indicators built on the safe feature extractor."""

from __future__ import annotations

import math
from typing import Any

from .url_features import extract_url_features


def analyze_url_risk(url: Any, *, domain_age_days: Any = None) -> dict[str, Any]:
    """Return a heuristic URL signal; no DNS, HTTP, or external lookup is done."""
    features = extract_url_features(url, domain_age_days=domain_age_days)
    if not features["is_valid"]:
        return {
            "level": "UNKNOWN",
            "score": 0,
            "indicators": ["URL is missing or invalid"],
            "features": _json_safe_features(features),
        }

    points = 0
    indicators: list[str] = []
    if features["uses_ip_address"]:
        points += 30
        indicators.append("URL host is an IP address")
    if features["has_credentials"]:
        points += 30
        indicators.append("URL contains embedded credentials")
    if features["suspicious_character_count"]:
        points += min(20, int(features["suspicious_character_count"]) * 10)
        indicators.append("URL contains unusual characters")
    if features["suspicious_pattern_count"]:
        points += min(25, int(features["suspicious_pattern_count"]) * 10)
        indicators.append("URL contains words commonly used in deceptive links")
    if features["length"] > 100:
        points += 10
        indicators.append("URL is unusually long")
    if features["subdomain_count"] >= 3:
        points += 10
        indicators.append("URL uses several subdomains")
    age = features["domain_age_days"]
    if age == age and age < 30:
        points += 15
        indicators.append("Provided domain age is under 30 days")
    points = min(100, points)
    level = "HIGH" if points >= 60 else "MEDIUM" if points >= 25 else "LOW"
    if not indicators:
        indicators.append("No configured URL risk indicators were found")
    return {
        "level": level,
        "score": points,
        "indicators": indicators,
        "features": _json_safe_features(features),
        "assessment_type": "offline heuristic; HTTPS does not establish trustworthiness",
    }


def _json_safe_features(features: dict[str, float]) -> dict[str, float | None]:
    """Convert missing numeric indicators to JSON null at the response boundary."""
    return {
        name: value if math.isfinite(value) else None
        for name, value in features.items()
    }
