"""Persistence and reusable analysis application services."""

from __future__ import annotations

import json
import os
import uuid
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from typing import Any, Mapping

from django.db import transaction
from django.utils.text import slugify

from backend.app.models import AnalysisReport, Product, ProductListing, RiskIndicator, Seller
from .fraud_service import FraudAnalysisService
from person2_fraud_intelligence.src.fraud_classifier import FraudClassifier
from person2_fraud_intelligence.src.price_anomaly import PriceAnomalyDetector
from person2_fraud_intelligence.src.price_model import PriceEstimator
from person2_fraud_intelligence.src.url_classifier import UrlRiskClassifier


class ModelsUnavailable(RuntimeError):
    """Raised when the endpoint needs a trained model artifact that is missing."""


@lru_cache(maxsize=1)
def get_classifier() -> FraudClassifier:
    """Load the classifier once per worker; never train during a request."""
    path = _model_path("TRUSTLENS_FRAUD_MODEL", "fraud_classifier_v2.joblib")
    try:
        return FraudClassifier.load(path)
    except Exception as exc:
        raise ModelsUnavailable(
            "The trained fraud classifier is unavailable. Follow the Person 2 training instructions before using this endpoint."
        ) from exc


@lru_cache(maxsize=1)
def get_price_detector() -> PriceAnomalyDetector | None:
    """Load the optional price model once per worker, independently of classification."""
    path = _model_path("TRUSTLENS_PRICE_MODEL", "price_anomaly_v1.joblib")
    if not Path(path).is_file():
        return None
    try:
        return PriceAnomalyDetector.load(path)
    except Exception as exc:
        raise ModelsUnavailable("The configured price anomaly model could not be loaded.") from exc


@lru_cache(maxsize=1)
def get_price_estimator() -> PriceEstimator | None:
    """Load the expected-price model once per worker; optional, like the detector."""
    path = _model_path("TRUSTLENS_PRICE_ESTIMATOR", "price_estimator_v1.joblib")
    if not Path(path).is_file():
        return None
    try:
        return PriceEstimator.load(path)
    except Exception as exc:
        raise ModelsUnavailable("The configured price estimator could not be loaded.") from exc


@lru_cache(maxsize=1)
def get_url_classifier() -> UrlRiskClassifier | None:
    """Load the merged URL-risk classifier once per worker; optional."""
    path = _model_path("TRUSTLENS_URL_MODEL", "url_risk_classifier_v1.joblib")
    if not Path(path).is_file():
        return None
    try:
        return UrlRiskClassifier.load(path)
    except Exception as exc:
        raise ModelsUnavailable("The configured URL classifier could not be loaded.") from exc


@lru_cache(maxsize=1)
def get_model_service() -> FraudAnalysisService:
    """Compose cached estimators into the unified listing service."""
    try:
        return FraudAnalysisService(classifier=get_classifier(), price_detector=get_price_detector())
    except Exception as exc:
        raise ModelsUnavailable("Required trained model files are unavailable.") from exc


def clear_model_service_cache() -> None:
    """Clear the process cache for tests or controlled model rotation."""
    get_model_service.cache_clear()
    get_classifier.cache_clear()
    get_price_detector.cache_clear()
    get_price_estimator.cache_clear()
    get_url_classifier.cache_clear()


def _model_path(environment_name: str, default_name: str) -> str:
    repo_root = Path(__file__).resolve().parents[3]
    return os.getenv(environment_name, str(repo_root / "person2_fraud_intelligence" / "models" / default_name))


@transaction.atomic
def persist_analysis_report(
    *,
    user,
    listing_data: Mapping[str, Any],
    seller_data: Mapping[str, Any] | None,
    image_analysis: Mapping[str, Any] | None,
    report_data: Mapping[str, Any],
) -> AnalysisReport:
    """Upsert product/listing entities and persist a point-in-time report snapshot."""
    listing = dict(listing_data)
    seller_values = dict(seller_data or {})
    product_external_id = str(listing.get("product_id") or f"product-{uuid.uuid4()}")
    product, _ = Product.objects.update_or_create(
        external_id=product_external_id,
        defaults={"title": listing.get("title", ""), "category": listing.get("category", "")},
    )

    seller = None
    seller_has_data = any(value is not None for key, value in seller_values.items() if key != "seller_id")
    if seller_values.get("seller_id") or seller_has_data:
        seller_external_id = str(seller_values.get("seller_id") or f"seller-{uuid.uuid4()}")
        seller, _ = Seller.objects.update_or_create(
            external_id=seller_external_id,
            defaults={
                "account_age_days": seller_values.get("seller_account_age"),
                "listing_count": seller_values.get("seller_listing_count"),
                "previous_reports": seller_values.get("seller_previous_reports"),
                "suspicious_listings": seller_values.get("seller_suspicious_listings"),
                "listing_frequency": seller_values.get("seller_listing_frequency"),
                "inconsistent_information": seller_values.get("inconsistent_seller_information"),
            },
        )

    listing_external_id = str(
        listing.get("listing_id")
        or (f"{product_external_id}:{seller.external_id}" if seller else f"{product_external_id}:user-{user.pk}")
    )
    product_listing, _ = ProductListing.objects.update_or_create(
        external_id=listing_external_id,
        defaults={
            "product": product,
            "seller": seller,
            "created_by": user,
            "price": listing.get("price"),
            "average_market_price": listing.get("average_market_price"),
            "url": listing.get("url", ""),
        },
    )

    risk = dict(report_data.get("risk_assessment") or {})
    seller_risk = dict(report_data.get("seller_risk") or {})
    report = AnalysisReport.objects.create(
        listing=product_listing,
        performed_by=user,
        fraud_prediction=report_data.get("fraud_prediction", ""),
        classification_probability=report_data.get("classification_probability"),
        probability_calibrated=report_data.get("probability_calibrated"),
        unified_score=risk.get("score"),
        unified_level=risk.get("level", AnalysisReport.RiskLevel.UNKNOWN),
        price_anomaly=_json_safe(report_data.get("price_anomaly") or {}),
        seller_risk=_json_safe(seller_risk),
        url_risk=_json_safe(report_data.get("url_risk") or {}),
        image_analysis=_json_safe(image_analysis) if image_analysis else None,
        explanations=_json_safe(report_data.get("explanations") or []),
        model_explanations=_json_safe(report_data.get("model_explanations") or []),
        report_data=_json_safe(report_data),
        input_snapshot=_json_safe({"listing": listing, "seller": seller_values, "image_analysis": image_analysis}),
    )
    _create_indicators(report, report_data)
    return report


def _create_indicators(report: AnalysisReport, data: Mapping[str, Any]) -> None:
    price = data.get("price_anomaly") or {}
    if price.get("is_anomaly"):
        _add_indicator(report, "price", "unusual-price", price.get("reason", "Unusual pricing pattern"), "HIGH", price.get("anomaly_score"))

    seller = data.get("seller_risk") or {}
    seller_level = seller.get("risk_level", "LOW")
    for index, description in enumerate(seller.get("risk_indicators") or []):
        _add_indicator(report, "seller", f"seller-signal-{index + 1}", description, seller_level, seller.get("observed_facts"))

    url = data.get("url_risk") or {}
    for index, description in enumerate(url.get("indicators") or []):
        _add_indicator(report, "url", f"url-signal-{index + 1}", description, url.get("level", "LOW"), url.get("score"))

    image = data.get("image_analysis") or {}
    if image.get("image_reuse_detected") or image.get("similarity_threshold_result"):
        _add_indicator(report, "image", "image-similarity", "Person 1 reported similar or reused imagery", "HIGH", image)

    if data.get("fraud_prediction") == "Suspicious":
        _add_indicator(report, "classification", "suspicious-classification", "Classifier marked this listing Suspicious", "HIGH", data.get("classification_probability"))


def _add_indicator(report, source: str, code: str, description: str, severity: str, observed: Any) -> None:
    if severity not in RiskIndicator.Severity.values:
        severity = RiskIndicator.Severity.MEDIUM if severity == "UNKNOWN" else RiskIndicator.Severity.LOW
    RiskIndicator.objects.create(
        report=report,
        source=source,
        code=slugify(code)[:80] or source,
        description=str(description)[:500],
        severity=severity,
        observed_value=_json_safe(observed),
    )


def _json_safe(value: Any) -> Any:
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if hasattr(value, "item"):
        return _json_safe(value.item())
    return str(value)


def release_models() -> None:
    """Drop cached estimators so a small container never holds them all at once."""
    import gc

    for cached in (get_model_service, get_classifier, get_price_detector, get_price_estimator, get_url_classifier):
        try:
            cached.cache_clear()
        except Exception:  # pragma: no cover - defensive
            pass
    gc.collect()
