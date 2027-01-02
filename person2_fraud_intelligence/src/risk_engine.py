"""Unified, configurable risk signal aggregation for listing review."""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any

from .explainability import explain_listing
from .image_ml_integration import combine_listing_and_image
from .seller_analysis import analyze_seller
from .url_risk import analyze_url_risk

DEFAULT_WEIGHTS = {
    "classification": 0.40,
    "price": 0.20,
    "seller": 0.20,
    "url": 0.10,
    "image": 0.10,
}


class RiskEngine:
    """Combine independent indicators into a review-priority score.

    The configured weights are renormalized over available signals. The 0–100
    result is a heuristic triage score, not a validated probability or finding.
    """

    def __init__(
        self,
        *,
        weights: Mapping[str, float] | None = None,
        medium_threshold: int = 30,
        high_threshold: int = 60,
    ) -> None:
        self.weights = dict(DEFAULT_WEIGHTS if weights is None else weights)
        if set(self.weights) != set(DEFAULT_WEIGHTS):
            raise ValueError(f"weights must define exactly: {', '.join(DEFAULT_WEIGHTS)}")
        if any(not isinstance(value, (int, float)) or value < 0 for value in self.weights.values()):
            raise ValueError("risk weights must be nonnegative numbers")
        if sum(self.weights.values()) <= 0:
            raise ValueError("at least one risk weight must be positive")
        if not 0 <= medium_threshold < high_threshold <= 100:
            raise ValueError("thresholds must satisfy 0 <= medium < high <= 100")
        self.medium_threshold = medium_threshold
        self.high_threshold = high_threshold

    def analyze_listing(
        self,
        listing_data: Mapping[str, Any],
        image_analysis: Mapping[str, Any] | None = None,
        *,
        fraud_classifier: Any = None,
        price_detector: Any = None,
        seller_data: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Return a unified structured report from available model outputs."""
        listing = combine_listing_and_image(listing_data, image_analysis)
        classifier_result = fraud_classifier.predict(listing) if fraud_classifier is not None else None
        price_result = None
        if price_detector is not None:
            try:
                if float(listing.get("price")) > 0:
                    price_result = price_detector.analyze(listing)
                else:
                    price_result = _missing_price_result(listing.get("product_id"))
            except (TypeError, ValueError):
                price_result = _missing_price_result(listing.get("product_id"))

        seller = dict(seller_data or {})
        seller.setdefault("seller_id", listing.get("seller_id"))
        for field in (
            "seller_account_age", "seller_listing_count", "seller_previous_reports",
            "seller_suspicious_listings", "seller_listing_frequency", "inconsistent_seller_information",
        ):
            if field not in seller and field in listing:
                seller[field] = listing[field]
        seller_result = analyze_seller(seller)
        url_result = analyze_url_risk(listing.get("url"), domain_age_days=listing.get("url_domain_age"))

        image_result = _image_report(listing, image_analysis)
        signals: dict[str, float] = {}
        if classifier_result is not None:
            signals["classification"] = float(classifier_result["classification_probability"])
        if price_result is not None and price_result["anomaly_score"] is not None:
            signals["price"] = float(price_result["anomaly_score"])
        if seller_result["risk_level"] != "UNKNOWN":
            signals["seller"] = float(seller_result["risk_score"]) / 100
        if url_result["level"] != "UNKNOWN":
            signals["url"] = float(url_result["score"]) / 100
        if image_result is not None:
            signals["image"] = image_result["risk_signal"]

        active_weight = sum(self.weights[name] for name in signals)
        score = None if active_weight == 0 else round(100 * sum(self.weights[name] * value for name, value in signals.items()) / active_weight)
        level = "UNKNOWN" if score is None else "HIGH" if score >= self.high_threshold else "MEDIUM" if score >= self.medium_threshold else "LOW"
        explanations: list[str] = []
        escalation = _severe_underpricing_escalation(listing, image_result, seller_result)
        if escalation:
            level = "HIGH"
            explanations.append(escalation)
        price_reason, market_signal = _price_vs_market(listing)
        if price_reason:
            explanations.append(price_reason)
        if "price" not in signals and market_signal is not None:
            signals["price"] = market_signal
        if price_result and price_result["is_anomaly"]:
            explanations.append("The listing price is unusual relative to the fitted price reference.")
        explanations.extend(seller_result["risk_indicators"])
        if url_result["level"] in {"MEDIUM", "HIGH"}:
            explanations.extend(url_result["indicators"])
        if image_result:
            if image_result["image_reuse_detected"]:
                explanations.append("Person 1 detected image reuse across listings.")
            elif image_result["similarity_score"] is not None and image_result["similarity_score"] >= 0.8:
                explanations.append("Person 1 reported high image similarity.")

        model_explanations = []
        if fraud_classifier is not None:
            model_explanations = explain_listing(fraud_classifier, listing, limit=5)
            explanations.extend(item["description"] for item in model_explanations if item["direction"] == "raises")

        return {
            "product_id": listing.get("product_id"),
            "fraud_prediction": classifier_result["prediction"] if classifier_result else "Not evaluated",
            "classification_probability": classifier_result["classification_probability"] if classifier_result else None,
            "probability_calibrated": classifier_result["probability_calibrated"] if classifier_result else None,
            "classification_probability_note": classifier_result["probability_note"] if classifier_result else None,
            "classification_threshold": classifier_result["threshold"] if classifier_result else None,
            "price_anomaly": price_result,
            "seller_risk": seller_result,
            "url_risk": {"level": url_result["level"], "score": url_result["score"], "indicators": url_result["indicators"]},
            "image_analysis": image_result,
            "risk_assessment": {
                "score": score,
                "level": level,
                "methodology": "weighted mean of available signals, renormalized to 100",
                "weights": {key: self.weights[key] for key in signals},
                "active_signals": list(signals),
                "escalation_applied": bool(escalation),
                "escalation_rule": (
                    "Price 70% or more below the supplied market average, together with a reused image "
                    "or a seller account younger than 30 days, forces HIGH regardless of the model score."
                    if escalation else None
                ),
                "score_note": "Review-priority heuristic; not a fraud probability or proof of fraud",
            },
            "explanations": _deduplicate(explanations),
            "model_explanations": model_explanations,
        }


def analyze_listing(
    listing_data: Mapping[str, Any],
    image_analysis: Mapping[str, Any] | None = None,
    **kwargs: Any,
) -> dict[str, Any]:
    """Convenience API for backend integration."""
    engine_options = kwargs.pop("engine_options", {})
    return RiskEngine(**engine_options).analyze_listing(listing_data, image_analysis, **kwargs)


def _image_report(listing: Mapping[str, Any], image_analysis: Mapping[str, Any] | None) -> dict[str, Any] | None:
    similarity = _bounded(listing.get("image_similarity_score"))
    reuse = _boolean(listing.get("image_reuse_detected"))
    count = _number(listing.get("number_of_similar_images"))
    threshold_result = _boolean(listing.get("similarity_threshold_result"))
    if similarity is None and reuse is None and count is None and threshold_result is None:
        return None
    signal = max(float(similarity or 0), 1.0 if reuse else 0.0, 0.85 if threshold_result else 0.0)
    return {
        "image_reuse_detected": reuse,
        "similarity_score": similarity,
        "number_of_similar_images": int(count) if count is not None else None,
        "similarity_threshold_result": threshold_result,
        "risk_signal": round(signal, 4),
        "source": "Person 1 image analysis",
    }


def _bounded(value: Any) -> float | None:
    number = _number(value)
    return number if number is not None and 0 <= number <= 1 else None


def _number(value: Any) -> float | None:
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) and result >= 0 else None


def _boolean(value: Any) -> bool | None:
    if value is None:
        return None
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in {"1", "true", "yes"}:
            return True
        if normalized in {"0", "false", "no"}:
            return False
        return None
    if value in (0, 1, False, True):
        return bool(value)
    return None




def _severe_underpricing_escalation(
    listing: Mapping[str, Any],
    image_result: Mapping[str, Any] | None,
    seller_result: Mapping[str, Any],
) -> str | None:
    """Force HIGH for extreme underpricing corroborated by a second signal.

    Deliberately explicit: price at most 30% of the supplied market average
    (70% or more below) plus a reused image or a seller account younger than
    30 days. Nothing else triggers it, and the report says it happened.
    """
    try:
        price = float(listing.get("price"))
        market = float(listing.get("average_market_price"))
    except (TypeError, ValueError):
        return None
    if not (math.isfinite(price) and math.isfinite(market)) or price <= 0 or market <= 0:
        return None
    if price / market > 0.30:
        return None
    reused = bool(image_result and image_result.get("image_reuse_detected"))
    age = (seller_result.get("observed_facts") or {}).get("seller_account_age")
    new_seller = isinstance(age, (int, float)) and math.isfinite(age) and age < 30
    if not (reused or new_seller):
        return None
    percentage = (1 - price / market) * 100
    evidence = []
    if reused:
        evidence.append("a reused product image")
    if new_seller:
        evidence.append(f"a seller account {age:.0f} days old")
    return (
        f"Raised to HIGH: the price is {percentage:.0f}% below the market average "
        f"and the listing also shows {' and '.join(evidence)}"
    )

def _price_vs_market(listing: Mapping[str, Any]) -> tuple[str | None, float | None]:
    """Readable price-versus-market sentence plus a deterministic signal.

    This works without any trained artifact: it only compares the supplied
    listing price with the supplied market average. The signal is used only
    when no trained price reference is available.
    """
    try:
        price = float(listing.get("price"))
        market = float(listing.get("average_market_price"))
    except (TypeError, ValueError):
        return None, None
    if not (math.isfinite(price) and math.isfinite(market)) or price <= 0 or market <= 0:
        return None, None
    difference = (price - market) / market * 100
    currency = str(listing.get("currency") or "").strip().upper()
    unit = f" {currency}" if currency else ""
    if abs(difference) < 1:
        reason = f"Listed at {price:,.0f}{unit}, in line with the {market:,.0f}{unit} market average"
    else:
        direction = "below" if difference < 0 else "above"
        reason = f"Listed at {price:,.0f}{unit}, {abs(difference):.0f}% {direction} the {market:,.0f}{unit} market average"
    if difference <= -60:
        signal = 0.9
    elif difference <= -40:
        signal = 0.7
    elif difference <= -20:
        signal = 0.4
    else:
        signal = None
    return reason, signal

def _missing_price_result(product_id: Any = None) -> dict[str, Any]:
    return {
        "product_id": product_id,
        "anomaly_score": None,
        "is_anomaly": None,
        "classification": "Not evaluated",
        "reason": "A valid positive listing price was not supplied",
        "category_model": None,
        "contamination_fraction": None,
    }


def _deduplicate(values: list[str]) -> list[str]:
    return list(dict.fromkeys(values))
