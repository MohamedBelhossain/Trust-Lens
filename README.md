# TRUSTLENS

AI-assisted e-commerce listing review with a React dashboard, Django REST API, PostgreSQL persistence, and independent Python machine-learning modules.

## Architecture

- `frontend/`: React, Vite, Tailwind CSS, Axios, React Router, and Recharts.
- `backend/config/` and `backend/app/`: the only HTTP backend, implemented with Django and Django REST Framework.
- `person2_fraud_intelligence/`: independent tabular ML, price anomaly, seller, URL, explainability, and unified-risk modules.
- `person1_image_intelligence/`: a local image matching package using perceptual hashes and color histograms. It compares images supplied by an analyst and requires no pretrained weights or network calls.
- PostgreSQL stores users through Django's auth system, products, sellers, listings, analysis reports, and normalized risk indicators.

## Requirements

- Python 3.14 (Django 5.2.8+), Node.js 20.19+ or 22.12+, npm, and PostgreSQL 14+.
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

Person 1 and Person 2 share the four image fields in this request. Django validates them and passes them through the ML integration adapter. The API returns `400` for invalid input, `401` for missing/invalid auth, `404` for inaccessible report IDs, and `503` for missing trained artifacts. URL, seller, and image-only analysis can run without fraud model artifacts.

The optional `product.shop_signals` object can carry observed payment methods, contact-email type, SSL issuer details, domain-age category, review presence and score, and Tranco listing signals. TRUSTLENS does not fetch these values from the shop.

The React analysis page can upload a product image and reference images to `/api/image/analyze/`; it places the returned four shared fields into the complete-analysis request. The reference collection is supplied per request and is not persisted. The similarity method is a deterministic screening baseline, not a trained visual model or evidence of ownership.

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

The test settings do not change the PostgreSQL database configuration used by the application. The existing Person 2 Python unit tests can be run with `python -m pytest person2_fraud_intelligence/tests -q`.

## Security and operational notes

- URL analysis parses the supplied string locally and makes no DNS or HTTP request.
- Joblib model artifacts are executable serialization. Load only artifacts produced by a trusted training run.
- Keep `DJANGO_DEBUG=false`, use a strong secret, restrict `ALLOWED_HOSTS` and CORS origins, and serve the API over HTTPS in production.
- No model is trained during HTTP requests. Missing models produce an actionable 503 response rather than a fabricated result.
- PostgreSQL and model files are not committed. Development model artifacts are ignored by Git.
