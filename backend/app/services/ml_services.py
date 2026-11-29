"""Application service functions that call Person 2's standalone ML modules."""

from typing import Any, Mapping

from person2_fraud_intelligence.src.seller_analysis import analyze_seller as _analyze_seller
from person2_fraud_intelligence.src.url_risk import analyze_url_risk as _analyze_url

from .analysis_service import ModelsUnavailable, get_classifier, get_model_service, get_price_detector
from .image_service import normalize_image_results


def analyze_price(listing: Mapping[str, Any]) -> dict[str, Any]:
    detector = get_price_detector()
    if detector is None:
        raise ModelsUnavailable("Price model is not installed. Train it before calling this endpoint.")
    return detector.analyze(dict(listing))


def classify_listing(listing: Mapping[str, Any]) -> dict[str, Any]:
    return get_classifier().predict(dict(listing))


def analyze_seller(seller: Mapping[str, Any] | None) -> dict[str, Any]:
    return _analyze_seller(seller)


def analyze_url(url: str, *, domain_age_days: Any = None) -> dict[str, Any]:
    return _analyze_url(url, domain_age_days=domain_age_days)


def generate_risk_report(
    listing: Mapping[str, Any],
    image_analysis: Mapping[str, Any] | None = None,
    seller: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    service = get_model_service()
    image = normalize_image_results(image_analysis)
    report = service.analyze_listing(dict(listing), image or None)
    if seller:
        from person2_fraud_intelligence.src.seller_analysis import analyze_seller

        seller_report = analyze_seller(seller)
        report["seller_risk"] = seller_report
    return report
