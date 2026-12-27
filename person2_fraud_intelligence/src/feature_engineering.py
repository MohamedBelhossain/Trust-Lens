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
    "shop_domain_length",
    "shop_tld_length",
    "shop_www_present",
    "shop_url_digit_count",
    "shop_url_letter_count",
    "shop_url_dot_count",
    "shop_url_hyphen_count",
    "shop_card_payment",
    "shop_refund_payment",
    "shop_cash_on_delivery",
    "shop_crypto_payment",
    "shop_has_logo",
    "shop_has_trustpilot",
    "shop_trustpilot_score",
    "shop_has_sitejabber",
    "shop_in_tranco",
    "shop_tranco_rank",
)
NONNEGATIVE_INPUTS = {
    "price", "average_market_price", "seller_account_age",
    "seller_listing_count", "seller_previous_reports",
    "seller_suspicious_listings", "seller_listing_frequency",
    "url_domain_age", "number_of_similar_images", "shop_domain_length",
    "shop_tld_length", "shop_url_digit_count", "shop_url_letter_count",
    "shop_url_dot_count", "shop_url_hyphen_count", "shop_trustpilot_score",
    "shop_tranco_rank",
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
    "shop_domain_length", "shop_tld_length", "shop_www_present",
    "shop_url_digit_count", "shop_url_letter_count", "shop_url_dot_count",
    "shop_url_hyphen_count", "shop_card_payment", "shop_refund_payment",
    "shop_cash_on_delivery", "shop_crypto_payment", "shop_has_logo",
    "shop_has_trustpilot", "shop_trustpilot_score", "shop_has_sitejabber",
    "shop_in_tranco", "shop_tranco_rank",
)
CATEGORICAL_FEATURES = (
    "category", "shop_contact_email_type", "shop_ssl_issuer",
    "shop_ssl_organization", "shop_ssl_org_id", "shop_domain_age_signal",
)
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

    for column in CATEGORICAL_FEATURES:
        if column not in frame:
            frame[column] = np.nan
        frame[column] = frame[column].astype("string").str.strip().replace("", pd.NA)
        # sklearn imputers need ordinary missing values even when an optional
        # categorical input is entirely absent from this dataset or request.
        frame[column] = frame[column].astype(object).where(frame[column].notna(), np.nan)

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
    for column in (
        "shop_domain_length", "shop_tld_length", "shop_www_present",
        "shop_url_digit_count", "shop_url_letter_count", "shop_url_dot_count",
        "shop_url_hyphen_count",
    ):
        derived = pd.Series([record[column] for record in url_records], index=frame.index, dtype=float)
        frame[column] = frame[column].where(frame[column].notna(), derived)

    # Select a stable schema and discard identifiers, labels, and raw URLs.
    for column in FEATURE_COLUMNS:
        if column not in frame:
            frame[column] = np.nan
    result = frame.loc[:, FEATURE_COLUMNS].copy()
    for column in NUMERIC_FEATURES:
        result[column] = pd.to_numeric(result[column], errors="coerce")
    return result
