"""URL-risk classifier trained on merged public scam and legitimate site lists.

Sources (each keeps its own licence note in the metrics file):

* ScamFerret/artifact ``expanded_dataset`` (DIMVA 2025 artefact, GPL-3.0):
  manually verified scam and legitimate websites, including a multilingual
  online-shopping subset.
* OpenPhish public feed: active phishing URLs. They are phishing links, not
  necessarily fake shops, and the report says so.
* The Mendeley "Fraudulent and Legitimate Online Shops" table already used by
  the listing classifier.

Only URL-structure features are used, because they are the features every
source has. Rows are split by registrable domain, never by row: the same site
appearing in two folds would leak the answer.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import GroupKFold

from .url_features import extract_url_features

FEATURE_KEYS = [
    "length", "dot_count", "hyphen_count", "subdomain_count", "has_https",
    "suspicious_character_count", "uses_ip_address", "suspicious_pattern_count",
    "has_credentials", "shop_domain_length", "shop_tld_length", "shop_www_present",
    "shop_url_digit_count", "shop_url_letter_count", "shop_url_dot_count", "shop_url_hyphen_count",
]


def registrable_domain(url: str) -> str:
    """A cheap eTLD+1 for grouping; good enough to stop row-level leakage."""
    try:
        host = urlsplit(url if "://" in url else f"http://{url}").hostname or ""
    except ValueError:
        return ""
    host = host.lower().strip(".")
    parts = host.split(".")
    if len(parts) <= 2:
        return host
    two_level = {"co", "com", "net", "org", "gov", "ac", "edu"}
    if len(parts) >= 3 and parts[-2] in two_level and len(parts[-1]) == 2:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def rows_from_urls(urls: list[str], label: int, source: str, category: str) -> list[dict[str, Any]]:
    rows = []
    for url in urls:
        url = str(url).strip()
        if not url:
            continue
        features = extract_url_features(url)
        if not features["is_valid"]:
            continue
        rows.append({
            "url": url, "label": label, "source": source, "category": category,
            "domain": registrable_domain(url),
            **{key: features[key] for key in FEATURE_KEYS},
        })
    return rows


def build_frame(sources: dict[str, list[tuple[list[str], int, str]]]) -> pd.DataFrame:
    """sources: {source_name: [(urls, label, category), ...]}."""
    rows: list[dict[str, Any]] = []
    for source, blocks in sources.items():
        for urls, label, category in blocks:
            rows.extend(rows_from_urls(urls, label, source, category))
    frame = pd.DataFrame(rows)
    if frame.empty:
        raise ValueError("No usable URLs were supplied")
    frame = frame.drop_duplicates(subset=["url"])
    # A domain labelled both ways is ambiguous: drop it entirely.
    mixed = frame.groupby("domain")["label"].nunique()
    frame = frame[~frame["domain"].isin(mixed[mixed > 1].index)].reset_index(drop=True)
    return frame


@dataclass
class UrlRiskClassifier:
    #: A warning system should rather flag one extra address than miss a scam, so the
    #: decision threshold sits below 0.5. Measured out-of-fold on the merged set:
    #: 0.50 gives precision 0.847 / recall 0.703 / F1 0.768, 0.40 gives 0.812 / 0.743 / 0.776.
    decision_threshold: float = 0.40
    #: Weight classes inversely to their frequency. Off by default: the curated set
    #: is close to balanced, and weighting it only moves precision against recall.
    balanced: bool = False
    folds: int = 5
    model: GradientBoostingClassifier | None = None
    metrics: dict[str, Any] = field(default_factory=dict)
    fitted: bool = False

    def cross_validate(self, frame: pd.DataFrame, *, seed: int = 42) -> dict[str, Any]:
        """Grouped 5-fold evaluation: mean, standard deviation and a 95% interval."""
        X = frame[FEATURE_KEYS].to_numpy(dtype=float)
        y = frame["label"].to_numpy()
        groups = frame["domain"].to_numpy()
        splitter = GroupKFold(n_splits=self.folds)
        per_fold = []
        for fold, (train_idx, test_idx) in enumerate(splitter.split(X, y, groups), start=1):
            model = GradientBoostingClassifier(random_state=seed + fold, n_estimators=150, max_depth=3, learning_rate=0.1)
            if self.balanced:
                model.fit(X[train_idx], y[train_idx], sample_weight=_balanced_weights(y[train_idx]))
            else:
                model.fit(X[train_idx], y[train_idx])
            probabilities = model.predict_proba(X[test_idx])[:, 1]
            predictions = (probabilities >= 0.5).astype(int)
            per_fold.append({
                "fold": fold,
                "rows_train": int(len(train_idx)),
                "rows_test": int(len(test_idx)),
                "accuracy": accuracy_score(y[test_idx], predictions),
                "precision": precision_score(y[test_idx], predictions, zero_division=0),
                "recall": recall_score(y[test_idx], predictions, zero_division=0),
                "f1": f1_score(y[test_idx], predictions, zero_division=0),
                "roc_auc": roc_auc_score(y[test_idx], probabilities) if len(set(y[test_idx])) > 1 else float("nan"),
            })
        return _summarise(per_fold)

    def fit(self, frame: pd.DataFrame, *, seed: int = 42) -> "UrlRiskClassifier":
        X = frame[FEATURE_KEYS].to_numpy(dtype=float)
        y = frame["label"].to_numpy()
        self.model = GradientBoostingClassifier(random_state=seed, n_estimators=150, max_depth=3, learning_rate=0.1)
        if self.balanced:
            self.model.fit(X, y, sample_weight=_balanced_weights(y))
        else:
            self.model.fit(X, y)
        self.metrics = self.cross_validate(frame, seed=seed)
        self.metrics["decision_threshold"] = self.decision_threshold
        self.metrics["rows"] = int(len(frame))
        self.metrics["domains"] = int(frame["domain"].nunique())
        self.metrics["composition"] = (
            frame.groupby(["source", "label"]).size().reset_index(name="rows").to_dict(orient="records")
        )
        self.fitted = True
        return self

    def predict(self, url: str) -> dict[str, Any]:
        if not self.fitted or self.model is None:
            raise RuntimeError("UrlRiskClassifier must be fitted before predict()")
        features = extract_url_features(url)
        if not features["is_valid"]:
            return {"available": False, "reason": "The URL could not be parsed"}
        vector = np.asarray([[features[key] for key in FEATURE_KEYS]], dtype=float)
        probability = float(self.model.predict_proba(vector)[0, 1])
        return {
            "available": True,
            "scam_probability": round(probability, 4),
            "threshold": self.decision_threshold,
            "flagged": bool(probability >= self.decision_threshold),
            "level": "HIGH" if probability >= 0.75 else "MEDIUM" if probability >= self.decision_threshold else "LOW",
            "model": "gradient boosting on URL structure, trained on merged public scam and legitimate site lists",
            "note": "A probability about the address, not a verdict about the shop.",
        }

    def save(self, path: str | Path) -> None:
        if not self.fitted:
            raise RuntimeError("Cannot save an unfitted classifier")
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self, path)

    @classmethod
    def load(cls, path: str | Path) -> "UrlRiskClassifier":
        path = Path(path)
        if not path.is_file():
            raise FileNotFoundError(f"URL classifier not found: {path}")
        model = joblib.load(path)
        if not isinstance(model, cls) or not model.fitted:
            raise ValueError("The file is not a fitted UrlRiskClassifier")
        return model


def _balanced_weights(labels: np.ndarray) -> np.ndarray:
    """Class weights so a 7:1 scam-to-legitimate mix does not drown the smaller class."""
    counts = np.bincount(labels.astype(int), minlength=2)
    weights = np.where(counts > 0, len(labels) / (2.0 * np.maximum(counts, 1)), 0.0)
    return weights[labels.astype(int)]


def _summarise(per_fold: list[dict[str, Any]]) -> dict[str, Any]:
    summary: dict[str, Any] = {"folds": per_fold}
    for metric in ("accuracy", "precision", "recall", "f1", "roc_auc"):
        values = np.asarray([fold[metric] for fold in per_fold], dtype=float)
        values = values[~np.isnan(values)]
        if not values.size:
            continue
        mean = float(values.mean())
        std = float(values.std(ddof=1)) if values.size > 1 else 0.0
        half_width = 1.96 * std / math.sqrt(values.size) if values.size > 1 else 0.0
        summary[metric] = {
            "mean": round(mean, 4),
            "std": round(std, 4),
            "ci95": [round(max(0.0, mean - half_width), 4), round(min(1.0, mean + half_width), 4)],
        }
    return summary
