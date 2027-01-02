# TRUSTLENS

TRUSTLENS helps a shopper review an online offer before paying. Submit a shop link, a product image, or the full listing, and get one report that shows the evidence behind it, the checks it could not complete, and how much attention the offer deserves.

The signal that matters most in practice is image reuse: a scam listing usually reuses a real product photo. TRUSTLENS builds a perceptual fingerprint and a visual embedding for the uploaded image, searches the catalogue and the user's earlier reviews, and shows where the same picture appears.

![A TRUSTLENS review: HIGH review priority, the reused image found in another listing, and the reasons in plain words](docs/screenshots/04-verdict.png)

## What the application does

- **Public landing page** that explains the project, with **Login** and **Register**. Nothing is analysed before signing in.
- **Accounts** with a real email activation link (signed, 3-day expiry) and a **Cloudflare Turnstile** check on the sign-up form. A failed or unconfigured check refuses the registration; it never silently passes.
- **Profile page**: name, email (changing it re-sends an activation link), and password change that signs other devices out.
- **In-app admin panel** for accounts, review reports and catalogue products, for staff users only.
- **Image review**: perceptual hash (64-bit DCT) plus two MobileNetV2 embeddings per photo (the whole frame and its middle 70%), compared with the catalogue and earlier reviews, with the matches, their similarity and a plain sentence: *"This image also appears in 2 other listings in TRUSTLENS."*
- **Shop link review**: fetches one public page with SSRF guards and extracts visible evidence.
- **Full review**: listing, seller, price and image evidence combined into one weighted priority, with the reasons written out.
- **Saved history** of every report, reopenable with the evidence as it was recorded.

## Architecture

![TRUSTLENS architecture](docs/architecture.svg)

- `frontend/`: React, Vite, Tailwind CSS, Axios, React Router, Recharts. Pages: landing, register, verify, login, dashboard, full review, verdict, history, profile, admin.
- `backend/config/` and `backend/app/`: the only HTTP backend, Django and Django REST Framework, token authentication.
- `person1_image_intelligence/`: perceptual hashing and image comparison.
- `person2_fraud_intelligence/`: listing classifier, price anomaly model, seller and URL analysis, risk engine, explainability.
- `browser_extension/`: Manifest V3 extension that reads the product page and shows the verdict.
- PostgreSQL stores accounts, products, listings, sellers and reports; `backend/config/sqlite_settings.py` is a documented profile for running without a database server.

## Quick start (no database server)

```bash
python -m venv .venv && source .venv/bin/activate
python -m pip install -r requirements.txt

export DJANGO_SECRET_KEY='replace-this-with-a-random-secret'
export DJANGO_DEBUG=true
python manage.py migrate --settings=backend.config.sqlite_settings
python manage.py createsuperuser --settings=backend.config.sqlite_settings   # an administrator account
python manage.py seed_demo_catalog --settings=backend.config.sqlite_settings # 24 demo products with images
python manage.py runserver --settings=backend.config.sqlite_settings
```

In another terminal:

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Open `http://localhost:5173`. The full installation guide, including PostgreSQL, real email and the extension, is in [docs/INSTALL.md](docs/INSTALL.md).

`seed_demo_catalog` downloads product photos from the public [DummyJSON](https://dummyjson.com) sample API so the image search has a real catalogue to search. They are demonstration photos, not real shop listings, and they are not committed to the repository.

## Accounts, email and human verification

| Setting | Default | Purpose |
| --- | --- | --- |
| `EMAIL_BACKEND` | console backend | Development prints the activation link to the server log |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS` | empty | Real SMTP delivery; the code path is the same, only the backend changes |
| `DEFAULT_FROM_EMAIL` | `TRUSTLENS <no-reply@trustlens.local>` | Sender address |
| `FRONTEND_URL` | `http://localhost:5173` | Base of the activation link |
| `TURNSTILE_SITE_KEY` | `0x4AAAAAAHNyPY7zvBFTvcOy` | Public key used by the widget |
| `TURNSTILE_SECRET_KEY` | empty | Server-side verification key, environment only, never committed |
| `TURNSTILE_ENABLED` | `true` | Set to `false` only for automated tests |

Registration flow: the form asks for a username (3-30 characters, unique), an email address, a password and the same password again. The two passwords must match in the browser and again on the server, and the username must still be free when the request lands. The form solves the Turnstile widget, the server verifies the token at `https://challenges.cloudflare.com/turnstile/v0/siteverify`, the account is created inactive, and an activation link is emailed. Signing in before activation returns `403` with `code: email_not_verified` and the form offers to send the link again; the emailed link lands on `/verify/<token>`, confirms the address, and then leads to sign-in.

Two operational notes worth knowing before a demo:

- The Turnstile widget is registered for the hostname **localhost** (and `127.0.0.1`), so use one of those two hosts, not a LAN address, or the widget will not load.
- If the sender address is a free mailbox (Gmail, for example), strict receivers may place the activation message in spam. Say so when demonstrating, and check the spam folder before assuming the link failed.
- The hosted deployment sends activation mail through the Brevo HTTPS API (`deploy/brevo_email_backend.py`, used when `BREVO_API_KEY` is set), because Railway blocks outbound SMTP. Brevo blocks API calls from IP addresses the account has not authorised, so **activation email depends on the host's egress range being on the Brevo allowlist** (`app.brevo.com/security/authorised_ips`). The Railway egress IP changes on redeploys; the project authorises the range `152.55.181.0/24` rather than a single address. If mail starts failing with `401 ... unrecognised IP address`, that allowlist is the first thing to check.

## API

Register through `POST /api/auth/register/` with `username`, `email`, `password`, `password_confirm` and `turnstile_token`. After activation, sign in through `POST /api/auth/login/`; both return a DRF token, sent as `Authorization: Token <key>`.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/auth/config/` | Public sign-up settings (Turnstile site key) |
| POST | `/api/auth/register/` | Create an account and send the activation link |
| GET | `/api/auth/verify/{token}/` | Consume the activation link |
| POST | `/api/auth/resend-verification/` | Send the link again |
| POST | `/api/auth/login/` | Token login, refused until the email is confirmed |
| GET/PATCH | `/api/auth/profile/` | Read or update name and email |
| POST | `/api/auth/password/` | Change the password, revoke other tokens |
| POST | `/api/analysis/scan-image/` | **Image review**: where this image appears, plus a priority |
| POST | `/api/analysis/scan/` | Fetch one public shop page and save a review |
| POST | `/api/analysis/complete/` | Combined listing, seller, price and image review |
| POST | `/api/analysis/price/` | Price anomaly signal |
| POST | `/api/analysis/fraud/` | Listing classifier |
| POST | `/api/analysis/seller/` | Seller indicators |
| POST | `/api/analysis/url/` | Offline URL structure analysis |
| GET | `/api/analysis/history/` | The signed-in user's reports |
| GET | `/api/analysis/{id}/` | One report, with its evidence snapshot |
| GET | `/api/admin/summary/` | Counts for the admin panel (staff only) |
| GET/PATCH | `/api/admin/users/`, `/api/admin/users/{id}/` | Accounts (staff only) |
| GET | `/api/admin/reports/` | Every report (staff only) |
| GET/POST/PATCH/DELETE | `/api/admin/products/`, `/api/admin/products/{id}/` | Catalogue (staff only) |
| GET | `/api/health/` | Public application and database health |

Complete-analysis request shape:

```json
{
  "product": {
    "product_id": "P100",
    "title": "Wireless headphones",
    "category": "Electronics",
    "price": 129.99,
    "currency": "USD",
    "average_market_price": 199.99,
    "url": "https://shop.example/item",
    "url_domain_age": 240
  },
  "seller": {"seller_id": "S50", "seller_account_age": 520},
  "image_analysis": {"image_similarity_score": 0.91, "image_reuse_detected": true, "number_of_similar_images": 2}
}
```

Every complete-analysis response carries `explanations`, ordered from the most concrete evidence: the price-versus-market deviation in words, seller and URL indicators, image-reuse findings, then the strongest model contributions. An iPhone 18 Pro listed at 100 USD against a 780 USD market average, from a six-day-old seller whose image is reused, returns `HIGH` with the escalation reason first. The escalation rule is explicit: price at least 70% below the supplied market average, plus a reused image or a seller account younger than 30 days. It is recorded in `risk_assessment.escalation_applied`.

## How image reuse is decided

1. The browser checks the file type and size; the server checks them again (`400` for a missing or unreadable image, `413` above 10 MB).
2. The server decodes the image, applies EXIF orientation, converts to RGB, and builds:
   - a **64-bit DCT perceptual hash** for near-identical copies (resizing and recompression survive; a heavy crop does not);
   - **nine local tile hashes** (three overlapping regions, three steps each) that survive a crop of the whole-image hash;
   - a **1,280-D embedding** from pretrained MobileNetV2 with the classifier head removed, for visually close products.
3. The embedding is compared with every catalogue product's stored embedding (cosine similarity), and the hash by Hamming distance. The embedding ranks the results because it survives a crop; the hash decides the *same image* label and the tiles break ties. Catalogue signatures (hash, embedding, tiles) are computed once, when a product image is added, so a search never re-reads the catalogue.
4. A match is labelled **same image** when the hash distance is at most 6 of 64 bits, or when the embedding is at least 0.90 and the best tile distance is at most 12 (a cropped or lightly edited copy). Everything else in the ranked list is **visually similar**, with its similarity shown. Same-image matches sort first, then by similarity.
5. The catalogue is compared with **one matrix multiply**, not one Python iteration per product: the vectors are cached and rebuilt only when a product is added or changed. Measured on the same machine: 1,000 products 0.73 ms → 0.07 ms per query (10×), 5,000 products 4.37 ms → 0.96 ms (4.6×).
6. The count of same-image matches enters the verdict, and the report says it in one sentence. No match is reported as *not found*, never as *safe*.

The thresholds are measured, not guessed. On the 24-product demo catalogue no two distinct products are within 6 bits (closest pair: 10 bits), and a resized, recompressed copy of a catalogue image stays within 2 bits of its original.

Cropping is the case that needed work. Before, a crop of a catalogue photo was dropped behind the old 0.85 similarity cut and the product was not found. Now the embedding ranks every catalogue image and the tiles only confirm. Measured on the same 24 products, top-1 (the right product ranked first):

| Transformation | Before | After |
| --- | --- | --- |
| Resize to half + JPEG q70 | 24/24 | 24/24 |
| Corner crop, keep 80% x 80% | 19/24 | 24/24 |
| Centre crop, keep 70% x 70% | 8/24 | 24/24 |
| Rotate 5 degrees | 6/24 | 24/24 |

At scale the picture changes, and this is measured on a catalogue of 471 distinct products built from real photographs with the licence recorded per image (Open Food Facts, CC BY-SA 3.0; Wikimedia Commons, per-file licence). 150 catalogue photos, transformed, top-1 against 471 products:

| Transformation | Top-1 (of 150) |
| --- | --- |
| Resize to half + JPEG q70 | 149 |
| Corner crop, keep 80% x 80% | 145 |
| Centre crop, keep 70% x 70% | 140 |
| Rotate 5 degrees | 147 |
| Horizontal mirror | 150 |
| Grayscale | 150 |
| Pasted at 65% onto another photograph | 146 |

The similarity floor is now calibrated on that catalogue: an unrelated photograph peaks at 0.46 against the 471 products, so the floor is 0.55. Each photo is described twice, as a whole frame and as its middle 70%, and the two similarities are averaged: that is what lifts the composite case from 124 to 146, because a product pasted onto someone else's background is dominated by that background when only the whole frame is compared. A search costs 74-78 ms on CPU with a 2.3 MB embedding matrix. Memory was the thin margin: four uploads at once took the process to 498 MB of a 500 MB budget and made each search take 850 ms, because every upload ran its own PyTorch forward pass over every core. Inference is now serialised inside the process and PyTorch uses one intra-op thread, which brings the same four concurrent uploads to 453 MB and 276-314 ms per search, with a single steady-state search at 74-78 ms. The earlier 0.78 floor was calibrated on 24 products and was too high: it discarded true matches scoring 0.55-0.78, which is what made composites and centre crops fail. Protocol, manifests and limits are in [docs/retrieval-scale.json](docs/retrieval-scale.json) and [docs/crop-robustness.json](docs/crop-robustness.json); the catalogues are rebuilt with `person1_image_intelligence/scripts/build_retrieval_catalogue.py` and `build_commons_catalogue.py`.

Searching the 471-product catalogue with its own photos shows what a real catalogue looks like: 17 of the 471 (3.6%) share a picture with another product, almost always a same-brand pack shot reused across product lines, and none of them at low visual similarity. The label is doing its job, and it is evidence of a shared picture, not evidence of fraud. A hash match now also needs a cosine similarity of at least 0.60, so a blank or placeholder image cannot be called the same image.

One search takes about 25 ms on CPU over the 24-product demo catalogue, and the whole process stays under 350 MB with the model loaded. Tile hashing on its own did not solve cropping (1/24 on the corner crop: uniform tiles tie, and a true copy's best tile distance is no better than a different product's); the numbers, the exact transforms and what is still unproven are in [docs/crop-robustness.json](docs/crop-robustness.json). The evaluation and its limits are in [docs/REPORT.md](docs/REPORT.md).

## Model training

Model training is a command-line operation; HTTP requests never train models. Missing artifacts are reported as unavailable, never treated as trained models.

`person2_fraud_intelligence/models/fraud_classifier_v2.joblib` is committed, trained by this project's own `train` command from the Mendeley "Fraudulent and Legitimate Online Shops Dataset" (1,140 labelled shop URLs, CC BY 4.0, DOI 10.17632/m7xtkx7g5m.1). A fresh clone returns real classifier output with no training step. Reproduce it with:

```bash
python -m person2_fraud_intelligence.main prepare-online-shops --input datasets/Fraudulent_online_shops_dataset.csv --output datasets/processed/trustlens_online_shops.csv
python -m person2_fraud_intelligence.main train --input datasets/processed/trustlens_online_shops.csv --classifier-only --seed 42
```

On the held-out test split of that dataset the committed artifact scores accuracy 0.921, precision 0.945, recall 0.897, F1 0.920 and ROC-AUC 0.979; the full numbers are in `fraud_classifier_v2.joblib.metrics.json`.

The same pipeline re-evaluated with **5-fold cross-validation grouped by domain** (`python -m person2_fraud_intelligence.scripts.cross_validate_listing_model`) gives accuracy **0.922 ± 0.010** (95% CI 0.914–0.930), precision 0.983 ± 0.011, recall 0.862 ± 0.012, F1 **0.918 ± 0.008** and ROC-AUC **0.984 ± 0.006**: the single split was not optimistic. The dataset has 1,140 rows on 1,140 distinct domains, so grouping changes little here, and that is itself worth knowing.

It is also why the number needs a second reading. Domain grouping cannot test generalisation when every domain appears once, so the classifier was re-measured under protocols that move the data (`cross_validate_listing_protocols.py`, results in `fraud_classifier_v2.joblib.protocols.json`):

| Protocol | Accuracy | F1 | ROC-AUC |
| --- | --- | --- | --- |
| Random 5-fold (the published protocol) | 0.917 | 0.912 | 0.982 |
| Scored on top-level domains it never saw | 0.839 | 0.659 | 0.928 |
| Scored on certificate issuers it never saw | 0.911 | 0.811 | 0.973 |

On unseen TLDs recall falls from 0.856 to 0.601 and F1 from 0.912 to 0.659. The reason is the dataset, not a modelling slip: several TLDs in it are almost single-class (.lt, .ie and .pt are 100% legitimate, .shop is 84% fraudulent), so an unseen-TLD fold asks the classifier to call a whole national population it has only seen labelled one way. Neutralising the certificate-issuer identity features lifts unseen-TLD F1 to 0.693 and leaves the published protocol slightly better (0.916), at a small cost in unseen-TLD AUC (0.928 to 0.909). The temporal split in that file is marked invalid: the later domains are 99% fraudulent against 34% earlier, so it scores the class prior, not the model. Joblib artifacts are executable serialization: load only the artifact committed here or one you trained yourself.

For pipeline development only, generate clearly marked synthetic listings and train artifacts:

```bash
python -m person2_fraud_intelligence.main generate-synthetic --output /tmp/trustlens-listings.csv --rows 800 --seed 42
python -m person2_fraud_intelligence.main train --input /tmp/trustlens-listings.csv --seed 42
```

Synthetic data and its metrics are not evidence of real-world performance. Model outputs are screening signals, not proof of fraud.

### Committed expected-price model

`person2_fraud_intelligence/models/price_estimator_v1.joblib` is a ridge regression on TF-IDF features of the product description, trained on **real retail unit prices** from the UCI "Online Retail" table (a UK online gift retailer, 2011, CC BY 4.0): 539,361 sale lines covering 4,022 distinct product descriptions. It is reported under three protocols, because the first one flatters it: a random row split reaches **R² 0.852**, products it never saw inside product families it has seen reach **0.581**, and product families it never saw reach **0.182** (5-fold grouped cross-validation by category). A description whose words the model never saw is pulled toward the average price and gets a wider plausible band, which lifts the unseen-family figure to 0.182 from 0.161 and stops an unfamiliar product being called "far below market". All the numbers, the residual quantiles and the protocol are in `price_estimator_v1.joblib.metrics.json`, and the evaluation is reproducible with `person2_fraud_intelligence/scripts/train_price_model.py`. A 3,000-line sample of the prepared data is committed at `datasets/processed/trustlens_retail_prices_sample.csv`.

`POST /api/analysis/price/` now returns `price_expectation` next to the anomaly signal: the expected price for the description, a plausible range from the residual quantiles, and whether the listed price falls below that range. It answers "is this price plausible for a product described this way?", which is narrower than a market quote, and the response says so.

### Embedding model: MobileNetV2 by default, ResNet50 available

Both pretrained networks are supported (`TRUSTLENS_EMBEDDING_MODEL=resnet50` switches). Measured on the 24-product demo catalogue, CPU, with the same transforms (resize + JPEG q70, and a 20% crop):

| Model | Top-1 (resize) | Top-1 (crop) | Self similarity | Margin vs closest other | Mean similarity between different products |
| --- | --- | --- | --- | --- | --- |
| MobileNetV2 (1,280-D) | 1.00 | 1.00 | 0.83 / 0.86 | 0.27 / 0.28 | 0.30 |
| ResNet50 (2,048-D) | 1.00 | 1.00 | 0.85 / 0.90 | 0.25 / 0.31 | 0.26 |

Both are perfect at top-1 on this catalogue, so accuracy cannot separate them: MobileNetV2 stays the default (smaller, faster on CPU, vectors already stored) and ResNet50 is the documented option. Products store the model that produced their vector, and a search only compares vectors from the same model, so switching the setting requires re-embedding the catalogue (`seed_demo_catalog` or an admin re-save). The comparison is reproducible in [notebooks/compare_embedding_models.ipynb](notebooks/compare_embedding_models.ipynb) (Colab ready) and its raw output is `docs/embedding-model-comparison.json`.

### Committed URL-risk model, trained on 7,577 verified sites

`person2_fraud_intelligence/models/url_risk_classifier_v1.joblib` is a gradient-boosting classifier on URL-structure features. The dataset is rebuilt by `python -m person2_fraud_intelligence.scripts.build_url_dataset --sources <dir>`, which writes both the CSV and the manifest; every number below comes from that script and from `cross_validate_url_model`.

| Source | Licence | Rows after dedupe (legit / scam) |
| --- | --- | --- |
| ScamFerret/artifact `expanded_dataset` (DIMVA 2025 artefact), online shopping in 7 languages, cryptocurrency, investment | GPL-3.0 | 1,779 / 1,585 |
| Majestic Million, top 200k, 3,000 sampled | CC BY 3.0 | 2,977 / 0 |
| Mendeley Fraudulent and Legitimate Online Shops | CC BY 4.0 | 557 / 579 |
| OpenPhish public feed (phishing links, not necessarily shops) | public feed | 0 / 100 |
| **Total** | | **5,313 / 2,264 = 7,577 rows on 7,577 domains** |

Evaluation uses **5-fold cross-validation grouped by registrable domain**, so a site never appears in both training and test folds:

| Evaluation set | Accuracy | Precision | Recall | F1 | ROC-AUC |
| --- | --- | --- | --- | --- | --- |
| All 7,577 rows | 0.860 ± 0.004 (CI 0.856–0.864) | 0.826 ± 0.029 (CI 0.800–0.852) | 0.673 ± 0.018 (CI 0.658–0.689) | 0.741 ± 0.012 (CI 0.731–0.752) | 0.904 ± 0.009 (CI 0.896–0.912) |
| Online-shopping subset only (1136 rows) | 0.760 ± 0.008 (CI 0.752–0.767) | 0.747 ± 0.015 (CI 0.733–0.760) | 0.799 ± 0.034 (CI 0.769–0.828) | 0.771 ± 0.018 (CI 0.756–0.787) | 0.818 ± 0.021 (CI 0.800–0.837) |

The decision threshold is **0.35**, chosen by sweeping the pooled out-of-fold scores: at 0.35 precision 0.774 / recall 0.728 / F1 0.750, against 0.826 / 0.673 / 0.742 at 0.50. For a warning system a missed scam costs more than an extra warning. Calibration stays sane: `example.com` 0.17 (LOW), `google.com` 0.16 (LOW), a fake-shop-shaped address 0.75 (MEDIUM).

`POST /api/analysis/url/` returns this model's probability as `url_model`, and a shop-link scan (`/api/analysis/scan/`) stores it in the report so the verdict page can show it.

### Why more data would not have helped: the volume experiment

The obvious next step is a much larger labelled set. We built one: every downloadable labelled source, no sampling, deduplicated by registrable domain — **180,268 domains, 157,968 scam and 22,300 legitimate**. The same pipeline, the same grouped 5-fold protocol, scored **worse**: accuracy 0.632, precision 0.966, recall 0.601, F1 0.741, **ROC-AUC 0.809** against 0.904 on the curated set.

Per source, using out-of-fold scores, shows why:

| Source in the aggregate | Rows | Out-of-fold result |
| --- | --- | --- |
| Mendeley online shops | 1,134 | ROC-AUC **0.583** — chance |
| ScamFerret | 3,545 | ROC-AUC 0.946 |
| Majestic legitimate domains | 19,792 | **45%** flagged as scam at the chosen threshold |
| Phishing.Database active domains (MIT) | 155,700 | **81%** caught, which is what lifts aggregate precision |

The bulk source is 155,700 machine-generated phishing hosts: free-host subdomains and random labels. Training on them teaches "a random-looking host is a scam", which does not transfer to shop-shaped domains and actively pushes genuine shops toward fraud. Capping that list at 30,000 did not help either (ROC-AUC 0.805).

So the honest ceiling is **about 180,000 labelled domains that are freely obtainable**, and the bulk of that is a different kind of data. The millions of records cited in the literature are platform-internal (fake purchases and reviews), not published. The manifest at `datasets/processed/trustlens_url_dataset.manifest.json` records each source, its licence, its provenance and its counts, and `volume_experiment` in `url_risk_classifier_v1.metrics.json` carries this table.

## Checks and tests

```bash
python manage.py check
python manage.py test backend.app --settings=backend.config.test_settings
python -m pytest person2_fraud_intelligence/tests -q
```

41 Django tests cover the account flow (activation required before login, invalid and expired links, Turnstile refusal and fail-closed behaviour), the profile (name, email change resetting verification, password change), admin permissions (regular accounts are refused, staff can manage products), image reuse (a catalogue image is found again and raises the priority; an unknown image is not reported as a match), the expected-price model, the URL classifier, image robustness (a file that is not an image, a truncated PNG, an empty catalogue, a product added mid-session), plus the existing endpoint and persistence tests.

Build the frontend and run its unit tests:

```bash
cd frontend
npm install && npm run build
npm test          # node --test: the link-normalisation helper
```

`npm install && npm run build` is verified: Vite 7.3.8 builds the module graph with no errors, writing `dist/index.html`, `dist/assets/index-*.css` and one chunk per page.

## Report

The standalone project report (need, architecture, technical choices, the image-retrieval algorithm, tests, model limits and cross-category similarity cases) is [docs/REPORT.md](docs/REPORT.md), with the PDF next to it at [docs/REPORT.pdf](docs/REPORT.pdf).

## Screenshots

Real captures of the running application are in `docs/screenshots/`: landing page, register, dashboard, verdict with image reuse, history, profile, admin panel.

## Security and operational notes

- The standalone URL analysis parses the supplied string locally and makes no DNS or HTTP request. The authenticated shop scanner is the exception: it fetches only public HTTP(S) destinations, pins connections to resolved public IPs, rechecks redirects, uses short timeouts, and caps page and image response sizes.
- Uploaded images are analysed in memory and are not stored; the report keeps a perceptual fingerprint and the evidence, not the picture.
- Joblib model artifacts are executable serialization. Load only artifacts produced by a trusted training run.
- Sign-in, sign-up and the resend endpoint are throttled per client address (10/min, 20/hour, 10/hour by default; `TRUSTLENS_LOGIN_RATE`, `TRUSTLENS_REGISTER_RATE`, `TRUSTLENS_VERIFICATION_RATE`). A scope without a configured rate simply is not limited, so tests and small deployments are unaffected.
- Keep `DJANGO_DEBUG=false`, use a strong secret, restrict `ALLOWED_HOSTS` and CORS origins, and serve the API over HTTPS in production.
- No model is trained during HTTP requests. Missing models produce an actionable 503 response rather than a fabricated result.
- PostgreSQL data is not committed. The source dataset and the trained classifier artifact are committed so a clone runs without a training step; downloaded archives, dataset splits, extra models and generated reports stay in ignored paths.

## Browser extension

See [browser_extension/README.md](browser_extension/README.md). Load `browser_extension/` as an unpacked extension from `chrome://extensions`.
