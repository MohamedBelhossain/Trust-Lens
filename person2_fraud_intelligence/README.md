# TRUSTLENS Person 2: Fraud Intelligence

This package analyzes listing, seller, and URL metadata and accepts image results from `person1_image_intelligence`. It does not extract images or perform image similarity search.

## Components

- **Dataset preparation** validates target labels, maps `Legitimate` to 0 and `Suspicious` to 1, converts invalid or negative measurements to missing values, and creates stratified train, validation, and test splits. Outliers remain in the data; robust scaling limits their influence without deleting potentially useful rows. Imputation, scaling, and category encoding are fitted inside the training pipeline only.
- **Feature engineering** derives price difference, price ratio, relative price deviation, and numeric URL indicators. Identifiers and the target label never enter the model features.
- **Price anomaly detection** fits category-specific Isolation Forest models where enough training rows exist, with a global fallback for small or unseen categories. The anomaly score is 0–1, with higher values more unusual. It is the inverse empirical percentile of the Isolation Forest normality score against its training reference set. The configurable contamination fraction sets the lower-tail anomaly cutoff. This detects unusual pricing, not fraud or counterfeit status.
- **Fraud classification** compares class-weighted Logistic Regression with standard and depth-limited Random Forest candidates. Validation F1 selects the model and the probability threshold; sigmoid calibration is fitted using training data only where class counts allow. Accuracy, precision, recall, F1, confusion matrix, ROC-AUC, and PR-AUC are reported on a held-out test split. The calibrated output is a model estimate, not a validated real-world fraud probability.
- **Seller risk** reports recorded seller facts and a transparent point-based heuristic. One signal alone cannot yield HIGH. It is a review indicator, not a fraud finding.
- **URL analysis** parses strings locally and never opens URLs, resolves DNS, downloads files, or executes website content. Domain age is accepted only as caller-provided metadata. HTTPS is recorded as a feature and does not lower risk by itself or establish trust.
- **Explainability** reports transformed Random Forest feature importance (or absolute Logistic Regression coefficients) and local one-feature ablation effects. Ablation compares the model score with an input replaced by its training-set baseline. It is model-consistent but non-additive and is not a causal explanation. SHAP is not required.
- **Unified risk assessment** combines available classifier, price, seller, URL, and image signals using configurable weights. Defaults are 40%, 20%, 20%, 10%, and 10%; weights are renormalized over signals that are available. The integer 0–100 result is a triage score, not a probability or proof of fraud.

## Dataset format

CSV training files need a `label` column containing `Legitimate`/`Suspicious` (or 0/1). Useful optional columns are:

`product_id`, `seller_id`, `category`, `price`, `average_market_price`, `seller_account_age`, `seller_listing_count`, `seller_previous_reports`, `seller_suspicious_listings`, `seller_listing_frequency`, `inconsistent_seller_information`, `url`, `url_domain_age`, `image_similarity_score`, `image_reuse_detected`, `number_of_similar_images`, and `similarity_threshold_result`.

`price` is the listed price. `average_market_price` is a supplied comparison value and should be computed without using the target label. `image_similarity_score` should be in [0, 1]. Missing optional fields are supported. Numeric values below zero and out-of-range similarity/boolean values become missing and are imputed by the fitted model.

If you do not have a real dataset, the generator below creates **synthetic scenario data**. Its labels and feature patterns were constructed for software demonstrations; they do not represent observed fraud and cannot establish real-world accuracy.

## Setup and commands

Run commands from the repository root:

```bash
python -m pip install -r person2_fraud_intelligence/requirements.txt
python -m person2_fraud_intelligence.main generate-synthetic --output /tmp/trustlens-listings.csv --rows 800 --seed 42
python -m person2_fraud_intelligence.main prepare --input /tmp/trustlens-listings.csv --output-dir /tmp/trustlens-splits --seed 42
python -m person2_fraud_intelligence.main train --input /tmp/trustlens-listings.csv --model-output /tmp/trustlens-models/fraud_classifier_v1.joblib --price-model-output /tmp/trustlens-models/price_anomaly_v1.joblib --seed 42
python -m person2_fraud_intelligence.main evaluate --model /tmp/trustlens-models/fraud_classifier_v1.joblib --input /tmp/trustlens-splits/test.csv
```

The training command persists versioned model artifacts and a `.metrics.json` report using its own held-out test partition. The separate `evaluate` command should receive a genuinely held-out dataset; the example uses the deterministic test split written by `prepare`. Evaluation numbers from generated data only demonstrate that the pipeline runs. For real evaluation, use an independently collected and labeled dataset and preserve a true holdout set.

Predict a JSON object (or a CSV):

```bash
python -m person2_fraud_intelligence.main predict --model /tmp/trustlens-models/fraud_classifier_v1.joblib --listing listing.json
```

Produce one combined report. The image JSON can contain the four Person 1 fields directly; accepted aliases include `similarity_score`, `reuse_detected`, `similar_image_count`, and `threshold_result`.

```bash
python -m person2_fraud_intelligence.main analyze \
  --model /tmp/trustlens-models/fraud_classifier_v1.joblib \
  --price-model /tmp/trustlens-models/price_anomaly_v1.joblib \
  --listing listing.json --image-analysis image-results.json
```

Run the Person 2 automated tests with:

```bash
python -m pip install pytest
python -m pytest person2_fraud_intelligence/tests -q
```

## Python and backend integration

```python
from person2_fraud_intelligence.src.fraud_classifier import FraudClassifier
from person2_fraud_intelligence.src.price_anomaly import PriceAnomalyDetector
from person2_fraud_intelligence.src.risk_engine import RiskEngine

classifier = FraudClassifier.load("path/to/fraud_classifier_v1.joblib")
price_model = PriceAnomalyDetector.load("path/to/price_anomaly_v1.joblib")
report = RiskEngine().analyze_listing(
    listing_data,
    image_analysis={
        "image_similarity_score": 0.91,
        "image_reuse_detected": True,
        "number_of_similar_images": 3,
        "similarity_threshold_result": True,
    },
    fraud_classifier=classifier,
    price_detector=price_model,
)
```

The backend adapter is `backend.app.services.fraud_service.FraudAnalysisService`. It loads local artifacts once. Set `TRUSTLENS_FRAUD_MODEL` and optionally `TRUSTLENS_PRICE_MODEL` to trusted artifact paths. Start the backend from the repository root so the package import is available. Missing model artifacts are reported clearly; no model is considered trained just because a placeholder file exists.

Model files use joblib, which is executable serialization. Load only artifacts generated by this project or another source you trust. Keep generated data and models out of production until they have been checked against representative, independently labeled data.

## Limitations

- No real fraud dataset is currently supplied in the repository.
- Synthetic metrics are not evidence of real-world performance.
- Labels, collection practices, class balance, marketplace, and time period affect model behavior. Retrain and evaluate for the intended domain.
- Domain age is not fetched. URL indicators are coarse features, not a dedicated phishing verdict.
- Price anomaly, seller, URL, image, and combined risk scores are screening signals and require human review.
- This package provides service-level backend integration. HTTP schemas/routes and frontend wiring remain the responsibility of the main application layer.
