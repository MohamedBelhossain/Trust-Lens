"""Application service functions that call Person 2's standalone ML modules."""

from typing import Any, Mapping

from person2_fraud_intelligence.src.seller_analysis import analyze_seller as _analyze_seller
from person2_fraud_intelligence.src.url_risk import analyze_url_risk as _analyze_url

from .analysis_service import ModelsUnavailable, get_classifier, get_model_service, get_price_detector, get_price_estimator, get_url_classifier
from .image_service import normalize_image_results


def analyze_price(listing: Mapping[str, Any]) -> dict[str, Any]:
    """Price anomaly signal, plus what the trained expected-price model makes of it."""
    detector = get_price_detector()
    if detector is None:
        raise ModelsUnavailable("Price model is not installed. Train it before calling this endpoint.")
    record = dict(listing)
    result = detector.analyze(record)
    estimator = get_price_estimator()
    description = " ".join(str(record.get(key) or "") for key in ("title", "category", "brand")).strip()
    if estimator is not None and description:
        price = record.get("price")
        try:
            result["price_expectation"] = estimator.estimate(
                description, price=float(price) if price is not None else None, currency=record.get("currency")
            )
        except (TypeError, ValueError):
            result["price_expectation"] = {"available": False, "reason": "The price could not be evaluated"}
    else:
        result["price_expectation"] = {
            "available": False,
            "reason": "No trained expected-price model is installed, or the listing has no title to describe the product.",
        }
    return result


def classify_listing(listing: Mapping[str, Any]) -> dict[str, Any]:
    return get_classifier().predict(dict(listing))


def analyze_seller(seller: Mapping[str, Any] | None) -> dict[str, Any]:
    return _analyze_seller(seller)


def score_url(url: str) -> dict[str, Any]:
    """Only the trained URL classifier's verdict about the address."""
    classifier = get_url_classifier()
    if classifier is None:
        return {"available": False, "reason": "No trained URL classifier is installed."}
    try:
        return classifier.predict(url)
    except (TypeError, ValueError):
        return {"available": False, "reason": "The URL could not be scored"}


def analyze_url(url: str, *, domain_age_days: Any = None) -> dict[str, Any]:
    """Heuristic URL indicators, plus the trained URL-risk probability when installed."""
    result = _analyze_url(url, domain_age_days=domain_age_days)
    classifier = get_url_classifier()
    if classifier is None:
        result["url_model"] = {"available": False, "reason": "No trained URL classifier is installed."}
    else:
        try:
            result["url_model"] = classifier.predict(url)
        except (TypeError, ValueError):
            result["url_model"] = {"available": False, "reason": "The URL could not be scored"}
    return result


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
