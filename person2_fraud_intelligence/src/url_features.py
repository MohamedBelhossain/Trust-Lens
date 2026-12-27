"""Safe, offline URL feature extraction. No URL is opened or fetched."""

from __future__ import annotations

import ipaddress
import math
import re
from typing import Any
from urllib.parse import urlsplit

SUSPICIOUS_PATTERNS = ("login", "verify", "account", "secure", "wallet", "gift", "free", "update")


def extract_url_features(url: Any, *, domain_age_days: Any = None) -> dict[str, float]:
    """Extract numeric features from a URL string without network access.

    Invalid URLs are marked by ``is_valid=0`` and produce safe zero-valued URL
    indicators. Domain age is accepted only as caller-supplied trusted metadata.
    """
    age = _finite_nonnegative(domain_age_days)
    empty = {
        "length": 0.0,
        "dot_count": 0.0,
        "hyphen_count": 0.0,
        "subdomain_count": 0.0,
        "has_https": 0.0,
        "suspicious_character_count": 0.0,
        "uses_ip_address": 0.0,
        "suspicious_pattern_count": 0.0,
        "has_credentials": 0.0,
        "is_valid": 0.0,
        "domain_age_days": age,
        "shop_domain_length": math.nan,
        "shop_tld_length": math.nan,
        "shop_www_present": math.nan,
        "shop_url_digit_count": math.nan,
        "shop_url_letter_count": math.nan,
        "shop_url_dot_count": math.nan,
        "shop_url_hyphen_count": math.nan,
    }
    if not isinstance(url, str) or not url.strip():
        return empty
    value = url.strip()
    candidate = value if "://" in value else f"http://{value}"
    try:
        parsed = urlsplit(candidate)
        hostname = parsed.hostname
        # Accessing .port also validates malformed port syntax.
        _ = parsed.port
        if parsed.scheme.lower() not in {"http", "https"} or not hostname:
            return empty
        hostname = hostname.rstrip(".").lower()
        if not hostname or any(ch.isspace() for ch in hostname):
            return empty
    except (ValueError, UnicodeError):
        return empty

    try:
        ipaddress.ip_address(hostname.strip("[]"))
        uses_ip = 1.0
        subdomains = 0
    except ValueError:
        uses_ip = 0.0
        host_parts = hostname.split(".")
        subdomains = max(0, len(host_parts) - 2)

    lower = value.lower()
    suspicious_chars = sum(value.count(char) for char in ("@", "%", "\\", "~"))
    host_parts = hostname.split(".")
    return {
        "length": float(len(value)),
        "dot_count": float(value.count(".")),
        "hyphen_count": float(value.count("-")),
        "subdomain_count": float(subdomains),
        "has_https": float(parsed.scheme.lower() == "https"),
        "suspicious_character_count": float(suspicious_chars),
        "uses_ip_address": uses_ip,
        "suspicious_pattern_count": float(sum(pattern in lower for pattern in SUSPICIOUS_PATTERNS)),
        "has_credentials": float(parsed.username is not None or parsed.password is not None),
        "is_valid": 1.0,
        "domain_age_days": age,
        "shop_domain_length": float(len(hostname)),
        "shop_tld_length": float(len(host_parts[-1])) if len(host_parts) > 1 else 0.0,
        "shop_www_present": float(hostname.startswith("www.")),
        "shop_url_digit_count": float(sum(character.isdigit() for character in value)),
        "shop_url_letter_count": float(sum(character.isalpha() for character in value)),
        "shop_url_dot_count": float(value.count(".")),
        "shop_url_hyphen_count": float(value.count("-")),
    }


def _finite_nonnegative(value: Any) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return math.nan
    return number if math.isfinite(number) and number >= 0 else math.nan
