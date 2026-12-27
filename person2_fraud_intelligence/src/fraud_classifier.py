"""Leakage-safe training and prediction for listing fraud classification."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.calibration import CalibratedClassifierCV
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, RobustScaler

from .data_preprocessing import clean_listings, split_dataset
from .evaluation import classification_metrics
from .feature_engineering import CATEGORICAL_FEATURES, FEATURE_COLUMNS, NUMERIC_FEATURES, engineer_features


def _make_pipeline(estimator: Any) -> Pipeline:
    numeric = Pipeline([
        ("imputer", SimpleImputer(strategy="median", add_indicator=True, keep_empty_features=True)),
        ("scaler", RobustScaler()),
    ])
    categorical = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent", keep_empty_features=True)),
        ("one_hot", OneHotEncoder(handle_unknown="ignore")),
    ])
    preprocessing = ColumnTransformer([
        ("numeric", numeric, list(NUMERIC_FEATURES)),
        ("categorical", categorical, list(CATEGORICAL_FEATURES)),
    ])
    return Pipeline([("preprocessing", preprocessing), ("classifier", estimator)])


class FraudClassifier:
    """Compare logistic regression and random forest, then calibrate the winner.

    Validation data selects the model and classification threshold. The held-out
    test set is used once for final metrics. Returned confidence values are
    sigmoid-calibrated when the training partition has enough examples; they
    remain model estimates, not validated real-world fraud probabilities.
    """

    ARTIFACT_VERSION = 1

    def __init__(self, *, random_state: int = 42, n_estimators: int = 250) -> None:
        if n_estimators < 10:
            raise ValueError("n_estimators must be at least 10")
        self.random_state = random_state
        self.n_estimators = n_estimators
        self.pipeline: Any = None
        self.threshold = 0.5
        self.is_calibrated = False
        self.best_model_name: str | None = None
        self.model_comparison: dict[str, dict[str, Any]] = {}
        self.validation_metrics: dict[str, Any] = {}
        self.test_metrics: dict[str, Any] = {}
        self.training_rows = 0
        self.feature_baseline: dict[str, Any] = {}

    @property
    def is_trained(self) -> bool:
        return self.pipeline is not None

    def fit(
        self,
        listings: pd.DataFrame,
        *,
        test_size: float = 0.2,
        validation_size: float = 0.2,
    ) -> "FraudClassifier":
        """Train with stratified train/validation/test partitions and report holdout metrics."""
        clean = clean_listings(listings, require_label=True)
        splits = split_dataset(
            clean, random_state=self.random_state, test_size=test_size, validation_size=validation_size
        )
        X_train = engineer_features(splits.train)
        X_validation = engineer_features(splits.validation)
        X_test = engineer_features(splits.test)
        y_train = splits.train["label"].to_numpy(dtype=int)
        y_validation = splits.validation["label"].to_numpy(dtype=int)
        y_test = splits.test["label"].to_numpy(dtype=int)

        candidates: dict[str, Any] = {
            "logistic_regression": LogisticRegression(
                class_weight="balanced", max_iter=1000, random_state=self.random_state
            ),
            "random_forest": RandomForestClassifier(
                n_estimators=self.n_estimators,
                min_samples_leaf=2,
                class_weight="balanced_subsample",
                random_state=self.random_state,
                n_jobs=1,
            ),
            "random_forest_depth_12": RandomForestClassifier(
                n_estimators=self.n_estimators,
                max_depth=12,
                min_samples_leaf=3,
                class_weight="balanced_subsample",
                random_state=self.random_state,
                n_jobs=1,
            ),
        }
        fitted: dict[str, Pipeline] = {}
        self.model_comparison = {}
        for name, estimator in candidates.items():
            candidate = _make_pipeline(estimator)
            candidate.fit(X_train, y_train)
            fitted[name] = candidate
            validation_score = candidate.predict_proba(X_validation)[:, 1]
            self.model_comparison[name] = classification_metrics(y_validation, validation_score)

        # Prefer RF on an exact metric tie, reflecting its role as the primary model.
        winner = max(
            self.model_comparison,
            key=lambda name: (
                self.model_comparison[name]["f1"],
                self.model_comparison[name]["precision"],
                name == "random_forest",
            ),
        )
        selected = fitted[winner]
        counts = np.bincount(y_train, minlength=2)
        folds = min(3, int(counts.min()))
        if folds >= 2:
            self.pipeline = CalibratedClassifierCV(
                estimator=selected,
                method="sigmoid",
                cv=folds,
            )
            self.pipeline.fit(X_train, y_train)
            self.is_calibrated = True
        else:
            self.pipeline = selected
            self.is_calibrated = False
        self.best_model_name = winner
        self.training_rows = len(X_train)
        self.feature_baseline = _feature_baseline(X_train)
        validation_score = self.pipeline.predict_proba(X_validation)[:, 1]
        self.threshold = _best_f1_threshold(y_validation, validation_score)
        self.validation_metrics = classification_metrics(y_validation, validation_score, threshold=self.threshold)
        test_score = self.pipeline.predict_proba(X_test)[:, 1]
        self.test_metrics = classification_metrics(y_test, test_score, threshold=self.threshold)
        return self

    def predict(self, listing: Mapping[str, Any] | pd.DataFrame) -> dict[str, Any] | list[dict[str, Any]]:
        """Classify one listing or a frame using the same feature pipeline."""
        if not self.is_trained:
            raise RuntimeError("FraudClassifier must be fitted or loaded before predict()")
        single = isinstance(listing, Mapping)
        records = [dict(listing)] if single else listing.to_dict(orient="records")
        features = engineer_features(records)
        scores = self.pipeline.predict_proba(features)[:, 1]
        results = []
        for record, score in zip(records, scores, strict=True):
            results.append({
                "product_id": record.get("product_id"),
                "prediction": "Suspicious" if score >= self.threshold else "Legitimate",
                "classification_probability": float(score),
                "probability_calibrated": self.is_calibrated,
                "probability_note": "Model estimate; not a validated real-world fraud probability",
                "threshold": self.threshold,
                "model": self.best_model_name,
            })
        return results[0] if single else results

    def score(self, listing: Mapping[str, Any]) -> float:
        """Return the model's Suspicious class score, for fusion with other signals."""
        prediction = self.predict(listing)
        return float(prediction["classification_probability"])

    def evaluate(self, listings: pd.DataFrame) -> dict[str, Any]:
        """Evaluate a supplied labeled holdout without refitting any transforms."""
        if not self.is_trained:
            raise RuntimeError("FraudClassifier must be fitted or loaded before evaluate()")
        clean = clean_listings(listings, require_label=True)
        scores = self.pipeline.predict_proba(engineer_features(clean))[:, 1]
        return classification_metrics(clean["label"].to_numpy(dtype=int), scores, threshold=self.threshold)

    def save(self, path: str | Path) -> None:
        """Save a versioned model artifact. Only load files from trusted sources."""
        if not self.is_trained:
            raise RuntimeError("Cannot save an unfitted fraud classifier")
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump({
            "artifact_version": self.ARTIFACT_VERSION,
            "sklearn_version": sklearn.__version__,
            "classifier": self,
        }, path)

    @classmethod
    def load(cls, path: str | Path) -> "FraudClassifier":
        """Load an artifact created locally by this module; joblib is executable serialization."""
        path = Path(path)
        if not path.is_file():
            raise FileNotFoundError(f"Fraud classifier model not found: {path}")
        payload = joblib.load(path)
        if not isinstance(payload, dict) or payload.get("artifact_version") != cls.ARTIFACT_VERSION:
            raise ValueError("Unsupported or invalid fraud classifier artifact")
        classifier = payload.get("classifier")
        if not isinstance(classifier, cls) or not classifier.is_trained:
            raise ValueError("Artifact does not contain a trained FraudClassifier")
        return classifier


def _best_f1_threshold(y_true: np.ndarray, scores: np.ndarray) -> float:
    candidates = np.unique(np.concatenate(([0.0, 0.5, 1.0], scores)))
    best = (float("-inf"), float("-inf"), 0.5)
    for threshold in candidates:
        metrics = classification_metrics(y_true, scores, threshold=float(threshold))
        candidate = (metrics["f1"], metrics["precision"], float(threshold))
        if candidate[:2] > best[:2] or (candidate[:2] == best[:2] and candidate[2] > best[2]):
            best = candidate
    return float(best[2])


def _feature_baseline(features: pd.DataFrame) -> dict[str, Any]:
    baseline: dict[str, Any] = {}
    for column in FEATURE_COLUMNS:
        if column not in features:
            continue
        series = features[column]
        if column in CATEGORICAL_FEATURES:
            values = series.dropna()
            baseline[column] = values.mode().iloc[0] if len(values) else "unknown"
        else:
            values = pd.to_numeric(series, errors="coerce").dropna()
            baseline[column] = float(values.median()) if len(values) else 0.0
    return baseline
