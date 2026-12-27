import pandas as pd
import pytest

from person2_fraud_intelligence.src.data_preprocessing import clean_listings, load_listings, split_dataset
from person2_fraud_intelligence.src.feature_engineering import engineer_features
from person2_fraud_intelligence.src.image_ml_integration import combine_listing_and_image
from person2_fraud_intelligence.src.risk_engine import RiskEngine
from person2_fraud_intelligence.src.seller_analysis import analyze_seller
from person2_fraud_intelligence.src.synthetic_data import generate_synthetic_listings
from person2_fraud_intelligence.src.url_features import extract_url_features
from person2_fraud_intelligence.src.url_risk import analyze_url_risk


def test_dataset_clean_load_split_and_feature_engineering(tmp_path):
    frame = generate_synthetic_listings(100, random_state=3)
    frame.loc[0, "price"] = -9
    cleaned = clean_listings(frame)
    assert pd.isna(cleaned.loc[0, "price"])
    splits = split_dataset(cleaned, random_state=3)
    assert set(splits.train.label) == {0, 1}
    assert len(splits.train) + len(splits.validation) + len(splits.test) == len(frame)
    path = tmp_path / "listings.csv"
    frame.to_csv(path, index=False)
    assert len(load_listings(path)) == len(frame)
    features = engineer_features({"price": 50, "average_market_price": 100, "image_similarity_score": 4})
    assert features.loc[0, "price_difference"] == -50
    assert pd.isna(features.loc[0, "image_similarity_score"])
    assert "product_id" not in features


def test_invalid_labels_and_split_size():
    with pytest.raises(ValueError, match="Unsupported"):
        clean_listings(pd.DataFrame({"label": ["unknown"]}))
    with pytest.raises(ValueError, match="At least 12"):
        split_dataset(generate_synthetic_listings(20).iloc[:10])


def test_url_extraction_is_offline_safe_and_handles_invalid_values():
    safe = extract_url_features("https://shop.example/products")
    suspicious = extract_url_features("http://user@192.0.2.1/verify-account")
    invalid = extract_url_features("javascript:alert(1)")
    assert safe["is_valid"] == 1 and safe["has_https"] == 1
    assert suspicious["uses_ip_address"] == 1 and suspicious["has_credentials"] == 1
    assert invalid["is_valid"] == 0
    assert analyze_url_risk("https://shop.example")["level"] == "LOW"
    assert analyze_url_risk(None)["level"] == "UNKNOWN"


def test_online_shop_signals_are_used_and_url_fields_are_derived():
    features = engineer_features({
        "url": "https://www.example-shop.com",
        "shop_card_payment": 1,
        "shop_contact_email_type": 2,
        "shop_domain_age_signal": 0,
        "shop_ssl_issuer": "Example CA",
    })
    assert features.loc[0, "shop_domain_length"] == len("www.example-shop.com")
    assert features.loc[0, "shop_tld_length"] == 3
    assert features.loc[0, "shop_www_present"] == 1
    assert features.loc[0, "shop_card_payment"] == 1
    assert features.loc[0, "shop_contact_email_type"] == "2"
    assert features.loc[0, "shop_ssl_issuer"] == "Example CA"


def test_seller_risk_keeps_single_indicator_below_high():
    one_indicator = analyze_seller({"seller_account_age": 3})
    assert one_indicator["risk_level"] == "LOW"
    multiple = analyze_seller({"seller_previous_reports": 4, "seller_suspicious_listings": 3})
    assert multiple["risk_level"] == "HIGH"
    assert multiple["observed_facts"]["seller_previous_reports"] == 4
    assert analyze_seller({})["risk_level"] == "UNKNOWN"


def test_image_adapter_and_unified_risk_without_models():
    listing = {"product_id": "P1", "category": "phone", "price": 500, "average_market_price": 500,
               "url": "https://shop.example", "seller_account_age": 400}
    image = {"similarity_score": 0.91, "reuse_detected": True, "similar_image_count": 2, "threshold_result": True}
    combined = combine_listing_and_image(listing, image)
    assert combined["image_similarity_score"] == 0.91
    report = RiskEngine().analyze_listing(listing, image)
    assert report["product_id"] == "P1"
    assert report["image_analysis"]["image_reuse_detected"] is True
    assert report["risk_assessment"]["score"] is not None
    assert report["risk_assessment"]["methodology"].startswith("weighted mean")
    assert "classification" not in report["risk_assessment"]["active_signals"]
    no_image_report = RiskEngine().analyze_listing({"product_id": "P2", "url": "https://shop.example"})
    assert no_image_report["image_analysis"] is None
    assert "image" not in no_image_report["risk_assessment"]["active_signals"]


def test_risk_weight_validation():
    with pytest.raises(ValueError, match="exactly"):
        RiskEngine(weights={"classification": 1})
