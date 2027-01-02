# TRUSTLENS

TRUSTLENS helps shoppers review potentially fraudulent online shops before paying. The main checks accept a public shop URL or a screenshot/product image. A separate catalog visual-search feature supports the CBIR coursework requirements without replacing TRUSTLENS’s scam-detection purpose.

## Architecture

- `frontend/`: React, Vite, Tailwind CSS, Axios, React Router, and Recharts.
- `backend/config/` and `backend/app/`: the only HTTP backend, implemented with Django and Django REST Framework.
- `person2_fraud_intelligence/`: independent tabular ML, price anomaly, seller, URL, explainability, and unified-risk modules.
- `person1_image_intelligence/`: image comparison helpers using perceptual hashes and color histograms. Screenshot checks compare an uploaded image with images attached to previously flagged TRUSTLENS reports; unknown images stay unverified. The separate catalog search uses pretrained MobileNetV2 embeddings.
- `browser_extension/`: an early Chrome/Chromium extension that opens the current shop page in the signed-in TRUSTLENS app.
- PostgreSQL stores users through Django's auth system, products, sellers, listings, analysis reports, and normalized risk indicators.

## Requirements

- Python 3.10+ (Django 5.2.8+), Node.js 20.19+ or 22.12+, npm, and PostgreSQL 14+.
- Docker Compose is optional for starting PostgreSQL.

Install Python dependencies from the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Start PostgreSQL using Docker Compose:

```bash
docker compose up -d --wait db
```

The compose defaults are for local development only. For a local PostgreSQL service, create a database and role matching the `POSTGRES_*` settings instead. Set a private `DJANGO_SECRET_KEY`, and change the database password outside development.

In the repository root, set Django's environment and initialize the database:

```bash
export DJANGO_SECRET_KEY='replace-this-with-a-random-secret'
export DJANGO_DEBUG=true
export POSTGRES_DB=trustlens
export POSTGRES_USER=trustlens
export POSTGRES_PASSWORD=trustlens_dev
export POSTGRES_HOST=127.0.0.1
export POSTGRES_PORT=5432
python manage.py migrate
python manage.py check
python manage.py runserver
```

The API is available at `http://127.0.0.1:8000/api/`. The Django admin is at `/admin/`.

In another terminal, install and run the React dashboard:

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Open `http://localhost:5173`. Set `VITE_API_URL` in `frontend/.env` if Django uses another origin. Django CORS origins are configured with `CORS_ALLOWED_ORIGINS`.

## Train development ML artifacts

Model training is a command-line operation; HTTP requests never train models. A supervised classifier and price detector must be trained before the `/fraud/`, `/price/`, and `/complete/` model-backed endpoints can return ML results. Missing model artifacts are reported as unavailable; they are never treated as trained models.

### Committed classifier artifact

`person2_fraud_intelligence/models/fraud_classifier_v2.joblib` is committed, trained by this project's own `train` command from the Mendeley "Fraudulent and Legitimate Online Shops Dataset" (1,140 labelled shop URLs, CC BY 4.0, DOI 10.17632/m7xtkx7g5m.1). A fresh clone therefore returns real classifier output from `/api/analysis/fraud/`, `/api/analysis/complete/` and `/api/analysis/scan/` with no training step. Reproduce it with:

```bash
python -m person2_fraud_intelligence.main prepare-online-shops --input datasets/Fraudulent_online_shops_dataset.csv --output datasets/processed/trustlens_online_shops.csv
python -m person2_fraud_intelligence.main train --input datasets/processed/trustlens_online_shops.csv --classifier-only --seed 42
```

On the held-out test split of that dataset the committed artifact scores accuracy 0.921, precision 0.945, recall 0.897, F1 0.920 and ROC-AUC 0.979; the full numbers are in `fraud_classifier_v2.joblib.metrics.json`. They describe this dataset and this split, nothing else. Joblib artifacts are executable serialization: load only the artifact committed here or one you trained yourself.

For pipeline development only, generate clearly marked synthetic listings and train artifacts:

```bash
python -m person2_fraud_intelligence.main generate-synthetic --output /tmp/trustlens-listings.csv --rows 800 --seed 42
python -m person2_fraud_intelligence.main train --input /tmp/trustlens-listings.csv --seed 42
```

This writes versioned artifacts under `person2_fraud_intelligence/models/`. To train from real labeled data, provide a CSV with both `Legitimate` and `Suspicious` classes and the documented columns in [the Person 2 README](person2_fraud_intelligence/README.md). Synthetic data and its metrics are not evidence of real-world performance. Model outputs are screening signals, not proof of fraud.

## Authentication and API

Register through `POST /api/auth/register/` with `username`, `email`, and `password`. Sign in through `POST /api/auth/login/`; both return a DRF token. The frontend sends it as `Authorization: Token <key>`. Analysis, history, and account endpoints require authentication. `POST /api/auth/logout/` revokes the current token. Registration and login are public. Use HTTPS in production and rotate tokens through logout.

All analysis endpoints accept JSON:

| Method | Path | Purpose |
| --- | --- | --- |
| POST | `/api/image/analyze/` | Multipart image comparison. Send `image`, optional repeated `references`, and optional `threshold` (0–1); files are limited to 10 MB each and 20 references |
| POST | `/api/analysis/price/` | Currency-aware price anomaly signal; include a three-letter `currency` code |
| POST | `/api/analysis/fraud/` | Listing classifier output; requires a trained classifier |
| POST | `/api/analysis/seller/` | Transparent seller indicators; no trained model required |
| POST | `/api/analysis/url/` | Offline URL structure analysis; does not visit the URL |
| POST | `/api/analysis/complete/` | Combined analysis and saved report; requires the classifier |
| POST | `/api/analysis/scan/` | Fetch one public shop page, extract visible evidence, compare its primary image with prior checks, and save a scam-risk report; requires the classifier |
| POST | `/api/analysis/scan-image/` | Multipart `image` upload (10 MB max); compare its perceptual hash with prior flagged shop images and save a report. No known match returns `UNKNOWN`, never “safe” |
| GET | `/api/catalog/products/` | Product catalogue for the separate visual-search feature |
| POST | `/api/catalog/search/` | Multipart image search over precomputed product embeddings |
| GET | `/api/analysis/history/` | Current user's paginated reports |
| GET | `/api/analysis/{id}/` | One report owned by the current user |
| GET | `/api/health/` | Public application and database health |

Complete-analysis request shape:

```json
{
  "product": {
    "product_id": "P100",
    "listing_id": "L100",
    "title": "Wireless headphones",
    "category": "Electronics",
    "price": 129.99,
    "currency": "USD",
    "average_market_price": 199.99,
    "url": "https://shop.example/item",
    "url_domain_age": 240
  },
  "seller": {
    "seller_id": "S50",
    "seller_account_age": 520,
    "seller_listing_count": 14,
    "seller_previous_reports": 0
  },
  "image_analysis": {
    "image_similarity_score": 0.91,
    "image_reuse_detected": true,
    "number_of_similar_images": 2,
    "similarity_threshold_result": true
  }
}
```

Every complete-analysis response carries `explanations`, ordered from the most concrete evidence: the price-versus-market deviation in words, seller and URL indicators, image-reuse findings, then the strongest model contributions. The price deviation is computed from `price` and `average_market_price` even when no trained price reference exists, so an obviously underpriced listing is explained without a model. For example, an iPhone 18 Pro listed at 100 USD against a 780 USD market average, from a six-day-old seller whose image is reused, returns `HIGH` with "Raised to HIGH: the price is 87% below the market average and the listing also shows a reused product image and a seller account 6 days old" first. The escalation rule is explicit: price at least 70% below the supplied market average, plus a reused image or a seller account younger than 30 days. It is recorded in `risk_assessment.escalation_applied`.

Person 1 and Person 2 share the four image fields in this request. Django validates them and passes them through the ML integration adapter. The API returns `400` for invalid input, `401` for missing/invalid auth, `404` for inaccessible report IDs, and `503` for missing trained artifacts. `/api/analysis/scan-image/` uses saved flagged-image references and does not require the fraud classifier. A screenshot with no known match is inconclusive; add the shop URL for the broader model-backed review.

The optional `product.shop_signals` object can carry observed payment methods, contact-email type, SSL issuer details, domain-age category, review presence and score, and Tranco listing signals. The shop scanner automatically extracts a smaller subset from page HTML and JSON-LD. Domain age, independent review scores, seller history, market-price comparisons, and broad image-reuse results are not available from a single page scan and are shown as missing when not supplied.

The React analysis page can upload a product image and reference images to `/api/image/analyze/`; it places the returned four shared fields into the complete-analysis request. The reference collection is supplied per request and is not persisted. The similarity method is a deterministic screening baseline, not a trained visual model or evidence of ownership. URL scanning stores a 64-bit perceptual fingerprint for the page’s primary image and checks up to 500 of the signed-in user’s earlier scans from other shop domains. A match only means visual similarity; it does not establish that an image was stolen.

## Checks and tests

Run Django checks and API tests against the isolated SQLite test settings (runtime uses PostgreSQL):

```bash
python manage.py check
python manage.py test backend.app --settings=backend.config.test_settings
```

Build the frontend:

```bash
cd frontend
npm run build
```

`npm run build` has not been verified in the development sandbox used to prepare this repository: its npm registry access was too slow to install the full dependency tree within the command time limit. The frontend source itself was checked by bundling the complete module graph with esbuild, which succeeded. Run `npm install && npm run build` on a normal connection to confirm the production build.

The test settings do not change the PostgreSQL database configuration used by the application. The existing Person 2 Python unit tests can be run with `python -m pytest person2_fraud_intelligence/tests -q`.

## Security and operational notes

- The standalone URL analysis parses the supplied string locally and makes no DNS or HTTP request. The authenticated shop scanner is the exception: it fetches only public HTTP(S) destinations, pins connections to resolved public IPs, rechecks redirects, uses short timeouts, and caps page and image response sizes.
- Joblib model artifacts are executable serialization. Load only artifacts produced by a trusted training run.
- Keep `DJANGO_DEBUG=false`, use a strong secret, restrict `ALLOWED_HOSTS` and CORS origins, and serve the API over HTTPS in production.
- No model is trained during HTTP requests. Missing models produce an actionable 503 response rather than a fabricated result.
- PostgreSQL data is not committed. The source dataset and the trained classifier artifact are committed so a clone runs without a training step; downloaded archives, dataset splits, extra models and generated reports stay in ignored paths.

## Browser extension preview

Load `browser_extension/` as an unpacked extension from `chrome://extensions`. It opens the active page URL in the configured TRUSTLENS app; scanning still requires signing in to the web app. See [the extension guide](browser_extension/README.md).
