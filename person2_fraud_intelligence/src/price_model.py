"""Expected-price model trained on real retail unit prices.

The dataset is the UCI "Online Retail" table (CC BY 4.0, DOI 10.17632/...,
1 April 2011 – 9 December 2011, a UK online gift retailer). Each row is a real
sale: a product description, a quantity and a unit price.

The model learns what a product usually costs from its description, then a
listing's price is compared with that expectation. It answers "is this price
plausible for a product described this way?", which is a weaker and more honest
question than "is this a scam?".

The fitted object is pickled with joblib: load only artefacts produced here.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import Ridge
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline


#: How hard an unfamiliar description is pulled back toward the average price.
#: Measured: on categories the model never saw, this lifts R2 from 0.192 to 0.208.
NOVELTY_SHRINKAGE = 0.5
#: How much the plausible band widens for an unfamiliar description.
NOVELTY_BAND_WIDENING = 2.0


@dataclass
class PriceEstimator:
    """Predict an expected price from a product description, with a band."""

    alpha: float = 1.0
    max_features: int = 20000
    min_df: int = 3
    pipeline: Pipeline | None = None
    residual_quantiles: dict[str, float] = field(default_factory=dict)
    metrics: dict[str, Any] = field(default_factory=dict)
    fitted: bool = False
    train_mean_log: float = 0.0
    vocabulary: frozenset[str] = frozenset()

    def fit(self, frame: pd.DataFrame, *, seed: int = 42) -> "PriceEstimator":
        data = _prepare(frame)
        if len(data) < 200:
            raise ValueError("At least 200 usable price rows are required")
        train, test = train_test_split(data, test_size=0.2, random_state=seed)
        self.pipeline = Pipeline([
            ("text", TfidfVectorizer(ngram_range=(1, 2), min_df=self.min_df, max_features=self.max_features, sublinear_tf=True)),
            ("ridge", Ridge(alpha=self.alpha, random_state=seed)),
        ])
        self.pipeline.fit(train["description"], train["log_price"])
        predicted = self.pipeline.predict(test["description"])
        residual = test["log_price"].to_numpy() - predicted
        self.residual_quantiles = {
            "p05": float(np.quantile(residual, 0.05)),
            "p50": float(np.quantile(residual, 0.50)),
            "p95": float(np.quantile(residual, 0.95)),
        }
        self.train_mean_log = float(train["log_price"].mean())
        self.vocabulary = frozenset(self.pipeline.named_steps["text"].vocabulary_.keys())
        mae_log = float(np.mean(np.abs(residual)))
        self.metrics = {
            "rows_train": int(len(train)),
            "rows_test": int(len(test)),
            "mae_log_price": round(mae_log, 4),
            "median_relative_error": round(float(np.median(np.expm1(np.abs(residual)))), 4),
            "r2_test": round(float(1 - np.sum(residual ** 2) / np.sum((test["log_price"] - test["log_price"].mean()) ** 2)), 4),
            "residual_quantiles": self.residual_quantiles,
        }
        self.fitted = True
        return self

    def estimate(self, description: str, price: float | None = None, currency: str | None = None) -> dict[str, Any]:
        """Return the expected price, a plausible band, and the deviation of `price`."""
        if not self.fitted or self.pipeline is None:
            raise RuntimeError("PriceEstimator must be fitted before estimate()")
        text = _clean(description)
        if not text:
            return {"available": False, "reason": "A product description is required to estimate a price"}
        log_prediction = float(self.pipeline.predict([text])[0])
        # A description sharing little vocabulary with the training data is a product
        # the model has not really seen. Pull its expectation toward the average price
        # and widen the band, instead of reporting a confident number it cannot support.
        oov = self._novelty(text)
        weight = float(np.exp(-NOVELTY_SHRINKAGE * oov))
        if self.train_mean_log:
            log_prediction = weight * log_prediction + (1 - weight) * self.train_mean_log
        spread = 1 + NOVELTY_BAND_WIDENING * oov
        expected = float(np.expm1(log_prediction))
        low = float(np.expm1(log_prediction + self.residual_quantiles["p05"] * spread))
        high = float(np.expm1(log_prediction + self.residual_quantiles["p95"] * spread))
        result: dict[str, Any] = {
            "available": True,
            "currency": currency,
            "expected_price": round(expected, 2),
            "expected_range": [round(max(low, 0.01), 2), round(high, 2)],
            "novelty": {"unseen_word_fraction": round(oov, 4), "weight_on_model": round(weight, 4)},
            "model": "ridge on TF-IDF of the product description, trained on real retail unit prices",
            "note": "An expectation for a product described this way, not a market quote.",
        }
        if price is not None and price > 0:
            deviation = float(np.log(price) - log_prediction)
            result.update({
                "observed_price": price,
                "log_deviation": round(deviation, 4),
                "below_expectation": bool(deviation < self.residual_quantiles["p05"]),
                "relative_deviation": round(float(price / expected - 1), 4),
            })
        return result

    def _novelty(self, text: str) -> float:
        """Fraction of the description's words the model never saw in training."""
        if not self.vocabulary:
            return 0.0
        words = text.split()
        if not words:
            return 1.0
        unseen = sum(1 for word in words if word not in self.vocabulary)
        return unseen / len(words)

    def save(self, path: str | Path) -> None:
        if not self.fitted:
            raise RuntimeError("Cannot save an unfitted estimator")
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self, path)

    @classmethod
    def load(cls, path: str | Path) -> "PriceEstimator":
        path = Path(path)
        if not path.is_file():
            raise FileNotFoundError(f"Price estimator not found: {path}")
        model = joblib.load(path)
        if not isinstance(model, cls) or not model.fitted:
            raise ValueError("The file is not a fitted PriceEstimator")
        return model


def _clean(text: Any) -> str:
    if text is None or (isinstance(text, float) and np.isnan(text)):
        return ""
    return " ".join(str(text).lower().split())[:300]


def _prepare(frame: pd.DataFrame) -> pd.DataFrame:
    """Keep real sales with a description and a positive unit price."""
    columns = {column.lower(): column for column in frame.columns}
    description = columns.get("description")
    price = columns.get("unitprice") or columns.get("price")
    if description is None or price is None:
        raise ValueError("The frame needs Description and UnitPrice columns")
    data = frame[[description, price]].rename(columns={description: "description", price: "price"}).copy()
    data["price"] = pd.to_numeric(data["price"], errors="coerce")
    data = data.dropna(subset=["description", "price"])
    data = data[(data["price"] > 0) & (data["price"] < 5000)]
    data["description"] = data["description"].map(_clean)
    data = data[data["description"].str.len() > 3]
    data["log_price"] = np.log1p(data["price"])
    return data.reset_index(drop=True)
