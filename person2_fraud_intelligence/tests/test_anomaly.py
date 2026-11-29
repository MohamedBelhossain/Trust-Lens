import pandas as pd
import pytest

from person2_fraud_intelligence.src.price_anomaly import PriceAnomalyDetector
from person2_fraud_intelligence.src.risk_engine import RiskEngine
from person2_fraud_intelligence.src.synthetic_data import generate_synthetic_listings


def test_category_anomaly_score_direction_and_persistence(tmp_path):
    listings = generate_synthetic_listings(120, random_state=8)
    detector = PriceAnomalyDetector(min_category_samples=1000, random_state=8, n_estimators=20).fit(listings)
    ordinary = detector.analyze({"product_id": "p", "category": "phones", "price": 500, "average_market_price": 500})
    unusual = detector.analyze({"product_id": "x", "category": "phones", "price": 5000, "average_market_price": 500})
    assert 0 <= ordinary["anomaly_score"] <= 1
    assert 0 <= unusual["anomaly_score"] <= 1
    assert unusual["anomaly_score"] >= ordinary["anomaly_score"]
    assert unusual["is_anomaly"] is True
    assert unusual["category_model"] == "__global__"
    path = tmp_path / "price.joblib"
    detector.save(path)
    assert PriceAnomalyDetector.load(path).analyze({"category": "phones", "price": 5000}) == detector.analyze({"category": "phones", "price": 5000})


def test_anomaly_requires_valid_training_rows():
    with pytest.raises(ValueError):
        PriceAnomalyDetector(n_estimators=10).fit(pd.DataFrame({"price": [-1, 0]}))
    with pytest.raises(RuntimeError):
        PriceAnomalyDetector().analyze({"price": 10})


def test_unified_risk_skips_missing_price():
    detector = PriceAnomalyDetector(min_category_samples=1000, n_estimators=20).fit(
        generate_synthetic_listings(60, random_state=12)
    )
    report = RiskEngine().analyze_listing({"product_id": "missing-price", "url": "bad url"}, price_detector=detector)
    assert report["price_anomaly"]["is_anomaly"] is None
    assert "price" not in report["risk_assessment"]["active_signals"]
