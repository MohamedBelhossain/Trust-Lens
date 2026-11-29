"""Listing feature preparation shared by training and inference."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import numpy as np
import pandas as pd

from .url_features import extract_url_features

NUMERIC_INPUTS = (
    "price",
    "average_market_price",
    "seller_account_age",
    "seller_listing_count",
    "seller_previous_reports",
    "seller_suspicious_listings",
    "seller_listing_frequency",
    "url_domain_age",
    "image_similarity_score",
    "image_reuse_detected",
    "number_of_similar_images",
    "similarity_threshold_result",
)
NONNEGATIVE_INPUTS = {
    "price", "average_market_price", "seller_account_age",
    "seller_listing_count", "seller_previous_reports",
    "seller_suspicious_listings", "seller_listing_frequency",
    "url_domain_age", "number_of_similar_images",
}
URL_FEATURE_COLUMNS = (
    "url_length", "url_dot_count", "url_hyphen_count", "url_subdomain_count",
    "url_has_https", "url_suspicious_character_count", "url_uses_ip_address",
    "url_suspicious_pattern_count", "url_has_credentials", "url_is_valid",
)
NUMERIC_FEATURES = (
    "price", "average_market_price", "price_difference", "price_ratio",
    "price_deviation_pct", "seller_account_age", "seller_listing_count",
    "seller_previous_reports", "seller_suspicious_listings",
    "seller_listing_frequency", "url_domain_age", "image_similarity_score",
    "image_reuse_detected", "number_of_similar_images",
    "similarity_threshold_result", *URL_FEATURE_COLUMNS,
)
CATEGORICAL_FEATURES = ("category",)
FEATURE_COLUMNS = (*NUMERIC_FEATURES, *CATEGORICAL_FEATURES)


def engineer_features(data: pd.DataFrame | Mapping[str, Any] | list[Mapping[str, Any]]) -> pd.DataFrame:
    """Return a model-ready feature frame without fitting on the supplied data.

    The function is deterministic and can be used for one listing or a dataset.
    Invalid or negative measurements are represented as missing and are imputed
    by the fitted model preprocessing pipeline.
    """
    if isinstance(data, Mapping):
        frame = pd.DataFrame([dict(data)])
    elif isinstance(data, pd.DataFrame):
        frame = data.copy()
    else:
        frame = pd.DataFrame(list(data))

    for column in NUMERIC_INPUTS:
        if column not in frame:
            frame[column] = np.nan
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
        if column in NONNEGATIVE_INPUTS:
            frame.loc[frame[column] < 0, column] = np.nan
    frame.loc[~frame["image_similarity_score"].between(0, 1), "image_similarity_score"] = np.nan

    if "category" not in frame:
        frame["category"] = np.nan
    frame["category"] = frame["category"].astype("string").str.strip().replace("", pd.NA)

    market = frame["average_market_price"].where(frame["average_market_price"] > 0)
    frame["price_difference"] = frame["price"] - market
    frame["price_ratio"] = frame["price"] / market
    frame["price_deviation_pct"] = (frame["price"] - market) / market
    frame["image_reuse_detected"] = frame["image_reuse_detected"].where(
        frame["image_reuse_detected"].isin([0, 1])
    )
    frame["similarity_threshold_result"] = frame["similarity_threshold_result"].where(
        frame["similarity_threshold_result"].isin([0, 1])
    )

    urls = frame["url"] if "url" in frame else pd.Series([None] * len(frame), index=frame.index)
    domain_ages = frame["url_domain_age"]
    url_records = [
        extract_url_features(url, domain_age_days=age)
        for url, age in zip(urls, domain_ages, strict=False)
    ]
    for column in URL_FEATURE_COLUMNS:
        frame[column] = [record[column.removeprefix("url_")] for record in url_records]

    # Select a stable schema and discard identifiers, labels, and raw URLs.
    for column in FEATURE_COLUMNS:
        if column not in frame:
            frame[column] = np.nan
    result = frame.loc[:, FEATURE_COLUMNS].copy()
    for column in NUMERIC_FEATURES:
        result[column] = pd.to_numeric(result[column], errors="coerce")
    return result
