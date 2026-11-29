"""Explicitly synthetic listing data for development and pipeline demos only."""

from __future__ import annotations

import numpy as np
import pandas as pd

CATEGORIES = {
    "phones": 500.0,
    "cameras": 320.0,
    "headphones": 90.0,
    "watches": 180.0,
}


def generate_synthetic_listings(rows: int = 800, *, random_state: int = 42) -> pd.DataFrame:
    """Generate scenario-based, non-real data for demos and tests.

    The labels follow deliberately constructed scenarios and must never be
    treated as representative evidence of real fraud patterns or performance.
    """
    if rows < 12:
        raise ValueError("rows must be at least 12")
    rng = np.random.default_rng(random_state)
    category_names = np.array(list(CATEGORIES))
    categories = rng.choice(category_names, size=rows)
    suspicious = rng.binomial(1, 0.38, size=rows)
    market_prices = np.array([CATEGORIES[item] for item in categories]) * rng.lognormal(0, 0.12, rows)
    legitimate_factors = rng.lognormal(0, 0.18, rows)
    suspicious_factors = rng.choice([0.25, 1.8, 2.4], size=rows, p=[0.65, 0.25, 0.10]) * rng.lognormal(0, 0.12, rows)
    price_factor = np.where(suspicious == 1, suspicious_factors, legitimate_factors)
    prices = market_prices * price_factor

    seller_age = np.where(suspicious == 1, rng.integers(1, 100, rows), rng.integers(60, 2200, rows))
    seller_reports = np.where(suspicious == 1, rng.poisson(2.0, rows), rng.binomial(2, 0.12, rows))
    seller_listings = np.where(suspicious == 1, rng.integers(1, 45, rows), rng.integers(1, 90, rows))
    similar = np.where(suspicious == 1, rng.uniform(0.55, 0.99, rows), rng.uniform(0.0, 0.75, rows))
    reuse = np.where(suspicious == 1, rng.binomial(1, 0.60, rows), rng.binomial(1, 0.08, rows))
    domains = np.where(suspicious == 1, rng.integers(1, 180, rows), rng.integers(120, 6000, rows))
    urls = [
        f"http{'s' if secure else ''}://{'verify-' if risky else ''}shop-{i % 13}.example"
        for i, (secure, risky) in enumerate(zip(rng.binomial(1, 0.75, rows), suspicious, strict=True))
    ]

    frame = pd.DataFrame({
        "product_id": [f"DEMO-{i:05d}" for i in range(rows)],
        "seller_id": [f"SELLER-{i % max(rows // 5, 1):04d}" for i in range(rows)],
        "category": categories,
        "price": np.round(prices, 2),
        "average_market_price": np.round(market_prices, 2),
        "seller_account_age": seller_age.astype(float),
        "seller_listing_count": seller_listings.astype(float),
        "seller_previous_reports": seller_reports.astype(float),
        "seller_suspicious_listings": np.where(suspicious == 1, rng.integers(0, 4, rows), 0).astype(float),
        "seller_listing_frequency": np.where(suspicious == 1, rng.uniform(2, 14, rows), rng.uniform(0.1, 5, rows)),
        "url": urls,
        "url_domain_age": domains.astype(float),
        "image_similarity_score": np.round(similar, 4),
        "image_reuse_detected": reuse,
        "number_of_similar_images": np.where(reuse == 1, rng.integers(1, 8, rows), 0),
        "similarity_threshold_result": (similar >= 0.8).astype(int),
        "label": np.where(suspicious == 1, "Suspicious", "Legitimate"),
    })
    return frame
