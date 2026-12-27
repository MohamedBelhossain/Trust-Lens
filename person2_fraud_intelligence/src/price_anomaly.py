"""Category-aware unsupervised price anomaly detection."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest


@dataclass
class _PriceGroup:
    model: IsolationForest
    reference_decisions: np.ndarray
    threshold: float
    observations: int


class PriceAnomalyDetector:
    """Isolation Forest models fitted globally and per sufficiently large category.

    ``anomaly_score`` is in [0, 1], with higher values more unusual. It is the
    inverse empirical percentile of the model's decision function against the
    fitting reference set. ``is_anomaly`` uses a configurable lower-tail
    contamination threshold. This is a pricing outlier signal, not a fraud
    probability or a counterfeit determination.
    """

    def __init__(
        self,
        *,
        contamination: float = 0.05,
        min_category_samples: int = 25,
        random_state: int = 42,
        n_estimators: int = 150,
    ) -> None:
        if not 0 < contamination < 0.5:
            raise ValueError("contamination must be between 0 and 0.5")
        if min_category_samples < 2 or n_estimators < 10:
            raise ValueError("min_category_samples must be >= 2 and n_estimators >= 10")
        self.contamination = contamination
        self.min_category_samples = min_category_samples
        self.random_state = random_state
        self.n_estimators = n_estimators
        self.groups: dict[str, _PriceGroup] = {}
        self.currency_groups = False
        self.fitted = False

    def fit(self, listings: pd.DataFrame) -> "PriceAnomalyDetector":
        """Fit reference distributions from training listings only."""
        frame = _validated_frame(listings)
        if len(frame) < 2:
            raise ValueError("At least two valid listings are required")
        currencies = frame["currency"].dropna().unique().tolist() if "currency" in frame else []
        self.currency_groups = bool(currencies)
        if self.currency_groups:
            # Price distributions are only comparable within the same currency.
            for offset, (currency, currency_frame) in enumerate(frame.groupby("currency", dropna=True)):
                currency_key = f"currency::{currency}"
                self.groups[currency_key] = self._fit_group(currency_frame, self.random_state + offset)
                if "category" in currency_frame:
                    for category_offset, (category, group) in enumerate(currency_frame.groupby("category", dropna=True)):
                        if len(group) >= self.min_category_samples:
                            key = f"{currency_key}::category::{category}"
                            self.groups[key] = self._fit_group(
                                group, self.random_state + offset + category_offset + 1
                            )
        else:
            self.groups = {"__global__": self._fit_group(frame, self.random_state)}
            if "category" in frame:
                for offset, (category, group) in enumerate(frame.groupby("category", dropna=True)):
                    if len(group) >= self.min_category_samples:
                        self.groups[str(category)] = self._fit_group(group, self.random_state + offset + 1)
        self.fitted = True
        return self

    def analyze(self, listing: dict[str, Any] | pd.Series) -> dict[str, Any]:
        """Score one listing and report whether its price is in the anomaly tail."""
        if not self.fitted:
            raise RuntimeError("PriceAnomalyDetector must be fitted before analyze()")
        record = dict(listing)
        frame = _validated_frame(pd.DataFrame([record]))
        if frame.empty:
            raise ValueError("A positive price is required for anomaly analysis")
        row = frame.iloc[0]
        category = str(row.get("category")) if pd.notna(row.get("category")) else None
        currency = str(row.get("currency")) if pd.notna(row.get("currency")) else None
        if self.currency_groups:
            if currency is None or f"currency::{currency}" not in self.groups:
                return {
                    "product_id": record.get("product_id"),
                    "anomaly_score": None,
                    "is_anomaly": None,
                    "classification": "Not evaluated",
                    "reason": "A currency with a fitted price reference is required for price analysis",
                    "category_model": None,
                    "contamination_fraction": self.contamination,
                }
            currency_key = f"currency::{currency}"
            category_key = f"{currency_key}::category::{category}" if category else None
            group_key = category_key if category_key in self.groups else currency_key
            group = self.groups[group_key]
            model_name = group_key.removeprefix("currency::")
        else:
            group = self.groups.get(category, self.groups["__global__"])
            model_name = category if category in self.groups else "__global__"
        values = _price_features(frame)
        decision = float(group.model.decision_function(values)[0])
        # Higher is more anomalous: inverse empirical percentile of normality.
        percentile = float(np.searchsorted(np.sort(group.reference_decisions), decision, side="right") / len(group.reference_decisions))
        score = float(np.clip(1.0 - percentile, 0.0, 1.0))
        is_anomaly = bool(decision <= group.threshold)
        return {
            "product_id": record.get("product_id"),
            "anomaly_score": score,
            "is_anomaly": is_anomaly,
            "classification": "Potentially anomalous" if is_anomaly else "Normal",
            "reason": "Price differs from the fitted category or global pricing pattern" if is_anomaly else "Price is within the fitted reference range",
            "category_model": model_name,
            "contamination_fraction": self.contamination,
        }

    def analyze_many(self, listings: pd.DataFrame) -> list[dict[str, Any]]:
        return [self.analyze(row) for row in listings.to_dict(orient="records")]

    def save(self, path: str | Path) -> None:
        """Persist this fitted model. Only load files created by this project."""
        if not self.fitted:
            raise RuntimeError("Cannot save an unfitted detector")
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self, path)

    @classmethod
    def load(cls, path: str | Path) -> "PriceAnomalyDetector":
        """Load a trusted local model artifact; joblib files can execute code."""
        path = Path(path)
        if not path.is_file():
            raise FileNotFoundError(f"Price anomaly model not found: {path}")
        model = joblib.load(path)
        if not isinstance(model, cls) or not model.fitted:
            raise ValueError("The model file is not a fitted PriceAnomalyDetector")
        return model

    def _fit_group(self, frame: pd.DataFrame, seed: int) -> _PriceGroup:
        values = _price_features(frame)
        model = IsolationForest(
            n_estimators=self.n_estimators,
            contamination=self.contamination,
            random_state=seed,
            n_jobs=1,
        ).fit(values)
        decisions = model.decision_function(values)
        threshold = float(np.quantile(decisions, self.contamination))
        return _PriceGroup(model, np.asarray(decisions), threshold, len(frame))


def _validated_frame(listings: pd.DataFrame) -> pd.DataFrame:
    if not isinstance(listings, pd.DataFrame):
        raise TypeError("listings must be a pandas DataFrame")
    if "price" not in listings:
        raise ValueError("listings must include price")
    frame = listings.copy()
    frame["price"] = pd.to_numeric(frame["price"], errors="coerce")
    if "average_market_price" not in frame:
        frame["average_market_price"] = np.nan
    frame["average_market_price"] = pd.to_numeric(frame["average_market_price"], errors="coerce")
    frame = frame.loc[frame["price"].gt(0)].copy()
    if frame.empty:
        return frame
    frame.loc[~frame["average_market_price"].gt(0), "average_market_price"] = np.nan
    if "category" not in frame:
        frame["category"] = np.nan
    frame["category"] = frame["category"].astype("string")
    if "currency" in frame:
        frame["currency"] = frame["currency"].astype("string").str.strip().str.upper().replace("", pd.NA)
    frame["_price_rows"] = np.arange(len(frame))
    return frame.reset_index(drop=True)


def _price_features(frame: pd.DataFrame) -> np.ndarray:
    price = frame["price"].to_numpy(dtype=float)
    market = frame["average_market_price"].to_numpy(dtype=float)
    market_log = np.where(np.isfinite(market), np.log1p(market), np.nan)
    deviation = np.where(np.isfinite(market), np.log(price / market), np.nan)
    features = np.column_stack((np.log1p(price), market_log, deviation))
    # For listings without market data, category-specific price variation still
    # works through the first feature; median placeholders only affect other axes.
    for column in range(features.shape[1]):
        missing = ~np.isfinite(features[:, column])
        if missing.any():
            features[missing, column] = np.nanmedian(features[:, column]) if (~missing).any() else 0.0
    return features
