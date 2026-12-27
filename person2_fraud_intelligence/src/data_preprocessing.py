"""Dataset loading, validation, and leakage-safe split utilities."""

from __future__ import annotations

import json
from pathlib import Path
from typing import NamedTuple

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

LABEL_MAP = {
    "legitimate": 0,
    "legit": 0,
    "0": 0,
    "suspicious": 1,
    "fraudulent": 1,
    "1": 1,
}
NONNEGATIVE_COLUMNS = (
    "price", "average_market_price", "seller_account_age", "seller_listing_count",
    "seller_previous_reports", "seller_suspicious_listings", "seller_listing_frequency",
    "url_domain_age", "number_of_similar_images",
    "shop_domain_length", "shop_tld_length", "shop_url_digit_count",
    "shop_url_letter_count", "shop_url_dot_count", "shop_url_hyphen_count",
    "shop_trustpilot_score", "shop_tranco_rank",
)


class DatasetSplits(NamedTuple):
    train: pd.DataFrame
    validation: pd.DataFrame
    test: pd.DataFrame


def load_listings(path: str | Path) -> pd.DataFrame:
    """Read a CSV listing dataset and validate its target labels."""
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"Listing dataset does not exist: {path}")
    frame = pd.read_csv(path)
    if frame.empty:
        raise ValueError("Listing dataset is empty")
    return clean_listings(frame, require_label=True)


def clean_listings(frame: pd.DataFrame, *, require_label: bool = True) -> pd.DataFrame:
    """Normalize labels and convert invalid measurements to missing values.

    Outliers are retained: robust scaling in the model pipeline reduces their
    influence without silently discarding potentially informative listings.
    """
    if not isinstance(frame, pd.DataFrame):
        raise TypeError("frame must be a pandas DataFrame")
    result = frame.copy()
    if require_label and "label" not in result:
        raise ValueError("Dataset must include a 'label' column")
    if require_label:
        labels = result["label"].astype("string").str.strip().str.lower()
        mapped = labels.map(LABEL_MAP)
        if mapped.isna().any():
            values = sorted(labels[mapped.isna()].dropna().unique().tolist())
            raise ValueError(f"Unsupported or missing labels: {values}")
        result["label"] = mapped.astype("int8")

    for column in NONNEGATIVE_COLUMNS:
        if column in result:
            result[column] = pd.to_numeric(result[column], errors="coerce")
            result.loc[result[column] < 0, column] = np.nan
    for column in ("image_similarity_score",):
        if column in result:
            result[column] = pd.to_numeric(result[column], errors="coerce")
            result.loc[~result[column].between(0, 1), column] = np.nan
    for column in ("image_reuse_detected", "similarity_threshold_result"):
        if column in result:
            result[column] = pd.to_numeric(result[column], errors="coerce")
            result.loc[~result[column].isin([0, 1]), column] = np.nan
    for column in (
        "shop_www_present", "shop_card_payment", "shop_refund_payment",
        "shop_cash_on_delivery", "shop_crypto_payment", "shop_has_logo",
        "shop_has_trustpilot", "shop_has_sitejabber", "shop_in_tranco",
    ):
        if column in result:
            result[column] = pd.to_numeric(result[column], errors="coerce")
            result.loc[~result[column].isin([0, 1]), column] = np.nan
    for column, valid_values in (("shop_contact_email_type", range(4)), ("shop_domain_age_signal", range(3)), ("shop_ssl_org_id", range(1, 12))):
        if column in result:
            result[column] = pd.to_numeric(result[column], errors="coerce")
            result.loc[~result[column].isin(valid_values), column] = np.nan
    if "category" in result:
        result["category"] = result["category"].astype("string").str.strip().replace("", pd.NA)
    if require_label and result["label"].nunique() < 2:
        raise ValueError("Training data must contain both Legitimate and Suspicious labels")
    return result


def split_dataset(
    frame: pd.DataFrame,
    *,
    random_state: int = 42,
    test_size: float = 0.2,
    validation_size: float = 0.2,
) -> DatasetSplits:
    """Create stratified train/validation/test splits before fitting transforms."""
    clean = clean_listings(frame, require_label=True)
    if not 0 < test_size < 1 or not 0 < validation_size < 1:
        raise ValueError("test_size and validation_size must be between 0 and 1")
    counts = clean["label"].value_counts()
    if len(clean) < 12 or counts.min() < 4:
        raise ValueError("At least 12 rows and 4 examples per label are required for stratified splits")

    train_validation, test = train_test_split(
        clean, test_size=test_size, random_state=random_state, stratify=clean["label"]
    )
    adjusted_validation_size = validation_size / (1 - test_size)
    train, validation = train_test_split(
        train_validation,
        test_size=adjusted_validation_size,
        random_state=random_state,
        stratify=train_validation["label"],
    )
    return DatasetSplits(train.reset_index(drop=True), validation.reset_index(drop=True), test.reset_index(drop=True))


def save_splits(splits: DatasetSplits, directory: str | Path, *, random_state: int = 42) -> None:
    """Save split CSVs and a small provenance manifest."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    for name, frame in zip(("train", "validation", "test"), splits, strict=True):
        frame.to_csv(directory / f"{name}.csv", index=False)
    manifest = {
        "split_rows": {name: len(frame) for name, frame in zip(("train", "validation", "test"), splits, strict=True)},
        "random_state": random_state,
        "label_mapping": {"Legitimate": 0, "Suspicious": 1},
        "preprocessing_note": "Transformers are fitted on training data only during model training.",
    }
    (directory / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
