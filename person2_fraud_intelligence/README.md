# TRUSTLENS Person 2: Fraud Intelligence

This package analyzes listing, seller, and URL metadata and accepts image results from `person1_image_intelligence`. It does not extract images or perform image similarity search.

## Components

- **Dataset preparation** validates target labels, maps `Legitimate` to 0 and `Suspicious` to 1, converts invalid or negative measurements to missing values, and creates stratified train, validation, and test splits. Outliers remain in the data; robust scaling limits their influence without deleting potentially useful rows. Imputation, scaling, and category encoding are fitted inside the training pipeline only.
- **Feature engineering** derives price difference, price ratio, relative price deviation, and numeric URL indicators. Identifiers and the target label never enter the model features.
- **Price anomaly detection** fits Isolation Forest reference models separately for each currency, with category-specific models where enough rows exist and a currency-level fallback for small or unseen categories. A currency-trained model returns “Not evaluated” when the request omits a supported currency; it never compares different currency units. The anomaly score is 0–1, with higher values more unusual. It is the inverse empirical percentile of the Isolation Forest normality score against its training reference set. The configurable contamination fraction sets the lower-tail anomaly cutoff. This detects unusual pricing, not fraud or counterfeit status.
- **Fraud classification** compares class-weighted Logistic Regression with standard and depth-limited Random Forest candidates. Validation F1 selects the model and the probability threshold; sigmoid calibration is fitted using training data only where class counts allow. Accuracy, precision, recall, F1, confusion matrix, ROC-AUC, and PR-AUC are reported on a held-out test split. The calibrated output is a model estimate, not a validated real-world fraud probability.
- **Seller risk** reports recorded seller facts and a transparent point-based heuristic. One signal alone cannot yield HIGH. It is a review indicator, not a fraud finding.
- **URL analysis** parses strings locally and never opens URLs, resolves DNS, downloads files, or executes website content. Domain age is accepted only as caller-provided metadata. HTTPS is recorded as a feature and does not lower risk by itself or establish trust.
- **Explainability** reports transformed Random Forest feature importance (or absolute Logistic Regression coefficients) and local one-feature ablation effects. Ablation compares the model score with an input replaced by its training-set baseline. It is model-consistent but non-additive and is not a causal explanation. SHAP is not required.
- **Unified risk assessment** combines available classifier, price, seller, URL, and image signals using configurable weights. Defaults are 40%, 20%, 20%, 10%, and 10%; weights are renormalized over signals that are available. The integer 0–100 result is a triage score, not a probability or proof of fraud. When no trained price reference is available, the price signal falls back to a deterministic comparison of `price` against the supplied `average_market_price`: 0.9 when the listing is 60% or more below market, 0.7 at 40% or more, 0.4 at 20% or more, and no signal otherwise. The report always states the deviation in words, for example "Listed at 100 USD, 87% below the 780 USD market average". One explicit escalation sits on top of the weighted score: when the price is 70% or more below the supplied market average **and** the image is flagged as reused **or** the seller account is younger than 30 days, the level becomes `HIGH` whatever the classifier says, and the report records it in `risk_assessment.escalation_applied` with the sentence that triggered it. The rule is fixed in code, not tuned per request.

## Dataset format

CSV training files need a `label` column containing `Legitimate`/`Suspicious` (or 0/1). Useful optional columns are:

`product_id`, `seller_id`, `category`, `price`, `average_market_price`, `seller_account_age`, `seller_listing_count`, `seller_previous_reports`, `seller_suspicious_listings`, `seller_listing_frequency`, `inconsistent_seller_information`, `url`, `url_domain_age`, `image_similarity_score`, `image_reuse_detected`, `number_of_similar_images`, and `similarity_threshold_result`. Online-shop website signals are optional too: `shop_domain_length`, `shop_tld_length`, `shop_www_present`, `shop_url_digit_count`, `shop_url_letter_count`, `shop_url_dot_count`, `shop_url_hyphen_count`, payment-method flags, contact-email type, logo presence, SSL issuer and organization, domain-age signal, Trustpilot and SiteJabber signals, and Tranco rank.

For price analysis, `currency` is an optional three-letter ISO currency code. It is required for a model trained with currency-separated references. `average_market_price` must use that same currency.

`price` is the listed price. `average_market_price` is a supplied comparison value and should be computed without using the target label. `image_similarity_score` should be in [0, 1]. Missing optional fields are supported. Numeric values below zero and out-of-range similarity/boolean values become missing and are imputed by the fitted model.

If you do not have a real dataset, the generator below creates **synthetic scenario data**. Its labels and feature patterns were constructed for software demonstrations; they do not represent observed fraud and cannot establish real-world accuracy.

## Setup and commands

Run commands from the repository root:

```bash
python -m pip install -r person2_fraud_intelligence/requirements.txt
python -m person2_fraud_intelligence.main generate-synthetic --output /tmp/trustlens-listings.csv --rows 800 --seed 42
python -m person2_fraud_intelligence.main prepare --input /tmp/trustlens-listings.csv --output-dir /tmp/trustlens-splits --seed 42
python -m person2_fraud_intelligence.main train --input /tmp/trustlens-listings.csv --model-output /tmp/trustlens-models/fraud_classifier_v2.joblib --price-model-output /tmp/trustlens-models/price_anomaly_v1.joblib --seed 42
python -m person2_fraud_intelligence.main evaluate --model /tmp/trustlens-models/fraud_classifier_v2.joblib --input /tmp/trustlens-splits/test.csv
```

If a dataset has no price column, train only the fraud classifier with `--classifier-only`:

```bash
python -m person2_fraud_intelligence.main train --input /tmp/trustlens-shops.csv --classifier-only --model-output /tmp/trustlens-models/fraud_classifier_v2.joblib --seed 42
```

For the Mendeley `Fraudulent_online_shops_dataset.csv`, normalize its source columns and retain the supported shop signals before training:

```bash
python -m person2_fraud_intelligence.main prepare-online-shops --input datasets/Fraudulent_online_shops_dataset.csv --output datasets/processed/trustlens_online_shops.csv
python -m person2_fraud_intelligence.main train --input datasets/processed/trustlens_online_shops.csv --classifier-only --seed 42
```

## Committed classifier and its evaluation

The repository ships `person2_fraud_intelligence/models/fraud_classifier_v2.joblib`, trained by `main.py train --classifier-only` on the Mendeley "Fraudulent and Legitimate Online Shops Dataset" (1,140 rows, CC BY 4.0, DOI 10.17632/m7xtkx7g5m.1), which is committed at `datasets/Fraudulent_online_shops_dataset.csv`. On its held-out test split it scores accuracy 0.921, precision 0.945, recall 0.897, F1 0.920 and ROC-AUC 0.979; the full report sits beside the artifact as `fraud_classifier_v2.joblib.metrics.json`.

An earlier experiment scored the classifier on the ScamFerret September 2025 URL set (1,400 scam and 1,400 legitimate shopping sites across seven languages). The ScamFerret repository is GPL-3.0 and states no separate dataset license, so those lists and the splits derived from them were kept in ignored local paths. They are not in this repository, so those numbers cannot be reproduced from a clone and are not claimed here.

## Price reference data

No price-anomaly artifact is committed; the price signal is reported as unavailable until you train one. The original local `price_anomaly_v1.joblib` was trained from the OCODATA ecommerce product snapshot dated 2026-11-26 (CC BY 4.0, prices in 17 currencies). Neither that snapshot nor the derived `datasets/processed/trustlens_price_reference_2026-11.csv` is in this repository. Source page and download: [OCODATA ecommerce product dataset](https://ocodata.com/use-cases/ecommerce-product-dataset/). Rebuild it by running `train` without `--classifier-only` on a listings CSV that carries `price`, `average_market_price` and `currency`.

This source has no labeled fraud or price-anomaly outcomes. The detector is an unsupervised reference signal, trained separately by currency and broad product group. It has not been independently validated as a fraud detector, and a surprising price is not evidence of fraud by itself.

The backend defaults to `fraud_classifier_v2.joblib`.

The training command persists versioned model artifacts and a `.metrics.json` report using its own held-out test partition. The separate `evaluate` command should receive a genuinely held-out dataset; the example uses the deterministic test split written by `prepare`. Evaluation numbers from generated data only demonstrate that the pipeline runs. For real evaluation, use an independently collected and labeled dataset and preserve a true holdout set.

Predict a JSON object (or a CSV):

```bash
python -m person2_fraud_intelligence.main predict --model /tmp/trustlens-models/fraud_classifier_v2.joblib --listing listing.json
```

Produce one combined report. The image JSON can contain the four Person 1 fields directly; accepted aliases include `similarity_score`, `reuse_detected`, `similar_image_count`, and `threshold_result`.

```bash
python -m person2_fraud_intelligence.main analyze \
  --model /tmp/trustlens-models/fraud_classifier_v2.joblib \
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

classifier = FraudClassifier.load("path/to/fraud_classifier_v2.joblib")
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

- The shop classifier uses the Mendeley online-shop dataset; independent evaluation on a newer, separately collected labeled set is still needed.
- Synthetic metrics are not evidence of real-world performance.
- Labels, collection practices, class balance, marketplace, and time period affect model behavior. Retrain and evaluate for the intended domain.
- Domain age is not fetched. URL indicators are coarse features, not a dedicated phishing verdict.
- Price anomaly, seller, URL, image, and combined risk scores are screening signals and require human review.
- This package provides service-level backend integration. HTTP schemas/routes and frontend wiring remain the responsibility of the main application layer.
