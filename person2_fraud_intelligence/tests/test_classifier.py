import pandas as pd
import pytest

from person2_fraud_intelligence.src.fraud_classifier import FraudClassifier
from person2_fraud_intelligence.src.explainability import explain_listing, feature_importance
from person2_fraud_intelligence.src.synthetic_data import generate_synthetic_listings


def test_classifier_fit_predict_evaluate_and_persistence(tmp_path):
    listings = generate_synthetic_listings(180, random_state=5)
    classifier = FraudClassifier(random_state=5, n_estimators=20).fit(listings)

    assert classifier.best_model_name in {"logistic_regression", "random_forest"}
    assert set(classifier.model_comparison) == {
        "logistic_regression", "random_forest", "random_forest_depth_12"
    }
    assert 0 <= classifier.test_metrics["f1"] <= 1
    assert "confusion_matrix" in classifier.test_metrics
    assert classifier.test_metrics["roc_auc"] is not None
    prediction = classifier.predict(listings.iloc[0].to_dict())
    assert prediction["prediction"] in {"Legitimate", "Suspicious"}
    assert 0 <= prediction["classification_probability"] <= 1
    assert prediction["probability_note"].startswith("Model estimate")
    assert classifier.evaluate(listings.iloc[:40])["pr_auc"] is not None
    assert feature_importance(classifier, limit=3)
    assert all("description" in item for item in explain_listing(classifier, listings.iloc[0].to_dict(), limit=3))

    path = tmp_path / "fraud.joblib"
    classifier.save(path)
    loaded = FraudClassifier.load(path)
    assert loaded.predict(listings.iloc[0].to_dict()) == prediction


def test_classifier_rejects_invalid_training_data():
    with pytest.raises(ValueError, match="both"):
        FraudClassifier(n_estimators=10).fit(pd.DataFrame({"price": [2] * 12, "label": ["Legitimate"] * 12}))
