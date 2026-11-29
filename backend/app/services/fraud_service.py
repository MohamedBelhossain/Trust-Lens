"""Backend adapter for the Person 2 model and unified risk report."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Mapping

from person2_fraud_intelligence.src.fraud_classifier import FraudClassifier
from person2_fraud_intelligence.src.price_anomaly import PriceAnomalyDetector
from person2_fraud_intelligence.src.risk_engine import RiskEngine

_UNSET = object()


class FraudAnalysisService:
    """Load trusted local artifacts once and expose a backend-friendly method."""

    def __init__(
        self,
        classifier_path: str | Path | None = None,
        price_model_path: str | Path | None = None,
        *,
        risk_engine: RiskEngine | None = None,
        classifier: FraudClassifier | None = None,
        price_detector: PriceAnomalyDetector | None | object = _UNSET,
    ) -> None:
        repo_root = Path(__file__).resolve().parents[3]
        classifier_path = classifier_path or os.getenv(
            "TRUSTLENS_FRAUD_MODEL", repo_root / "person2_fraud_intelligence/models/fraud_classifier_v1.joblib"
        )
        price_model_path = price_model_path or os.getenv(
            "TRUSTLENS_PRICE_MODEL", repo_root / "person2_fraud_intelligence/models/price_anomaly_v1.joblib"
        )
        self.classifier = classifier or FraudClassifier.load(classifier_path)
        if price_detector is _UNSET:
            self.price_detector = PriceAnomalyDetector.load(price_model_path) if Path(price_model_path).is_file() else None
        else:
            self.price_detector = price_detector
        self.risk_engine = risk_engine or RiskEngine()

    def analyze_listing(
        self,
        listing_data: Mapping[str, Any],
        image_analysis: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Return the unified report, accepting image outputs from Person 1."""
        return self.risk_engine.analyze_listing(
            listing_data,
            image_analysis,
            fraud_classifier=self.classifier,
            price_detector=self.price_detector,
        )
