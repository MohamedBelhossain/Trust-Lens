# Installation and run guide

Two supported ways to run TRUSTLENS: a quick local run on SQLite (no database server), and the full PostgreSQL setup.

## 1. Quick local run (SQLite)

Requirements: Python 3.10+, Node.js 20.19+ or 22.12+, npm.

```bash
git clone https://github.com/MohamedBelhossain/Trust-Lens.git
cd Trust-Lens

python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
```

`requirements.txt` pulls Django, Django REST Framework, scikit-learn, pandas, Pillow, and CPU builds of torch and torchvision (used for the MobileNetV2 embeddings). The first visual search downloads the pretrained weights (about 14 MB) into the local torch cache.

```bash
export DJANGO_SECRET_KEY='replace-this-with-a-random-secret'
export DJANGO_DEBUG=true

python manage.py migrate --settings=backend.config.sqlite_settings
python manage.py createsuperuser --settings=backend.config.sqlite_settings
python manage.py seed_demo_catalog --settings=backend.config.sqlite_settings
python manage.py runserver --settings=backend.config.sqlite_settings
```

The API answers on `http://127.0.0.1:8000/api/`, the Django admin on `http://127.0.0.1:8000/admin/`.

```bash
cd frontend
npm install
cp .env.example .env                  # VITE_API_URL=http://127.0.0.1:8000/api
npm run dev
```

Open `http://localhost:5173` (use `localhost`, not a LAN address: the Turnstile widget is registered for `localhost` and `127.0.0.1`).

`seed_demo_catalog` downloads 24 product photos from the public DummyJSON sample API and stores a perceptual hash and an embedding for each one, so the image search has a catalogue to search. Without it the catalogue is empty and every image review honestly reports that it found nothing.

### Creating the first account

1. Open the landing page and choose **Register**.
2. Fill in username, email and password, solve the human-verification widget, submit.
3. Open the activation link from the email. With the development console email backend the link is printed in the `runserver` output; with SMTP it arrives in the mailbox.
4. Sign in, then open **Profile** to complete the name.
5. Give an account staff rights to see the admin panel:
   `python manage.py shell --settings=backend.config.sqlite_settings -c "from django.contrib.auth import get_user_model; u=get_user_model().objects.get(username='YOUR_USER'); u.is_staff=True; u.save()"`

## 2. Full setup (PostgreSQL)

```bash
docker compose up -d --wait db
export DJANGO_SECRET_KEY='replace-this-with-a-random-secret'
export DJANGO_DEBUG=true
export POSTGRES_DB=trustlens POSTGRES_USER=trustlens POSTGRES_PASSWORD=trustlens_dev
export POSTGRES_HOST=127.0.0.1 POSTGRES_PORT=5432
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

The compose defaults are for local development only. Change the password outside development, and keep `DJANGO_DEBUG=false` with a real `DJANGO_ALLOWED_HOSTS` and `CORS_ALLOWED_ORIGINS` in production.

## 3. Email delivery (activation links)

The development default is Django's console backend: the activation link is written to the server log and nothing is sent. To send real mail, set the environment; no code changes:

```bash
export EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
export EMAIL_HOST=smtp-relay.brevo.com
export EMAIL_PORT=587
export EMAIL_USE_TLS=true
export EMAIL_HOST_USER=your-smtp-user
export EMAIL_HOST_PASSWORD=your-smtp-key          # environment only, never commit it
export DEFAULT_FROM_EMAIL='TRUSTLENS <you@example.com>'
export FRONTEND_URL=http://localhost:5173
```

Notes from operating this: a free mailbox as sender (Gmail, for instance) is often accepted but strict receivers may file the message as spam, so check the spam folder before assuming the link failed. Activation links are signed and expire after 3 days (`EMAIL_VERIFICATION_MAX_AGE`).

## 4. Human verification (Cloudflare Turnstile)

```bash
export TURNSTILE_SITE_KEY=0x4AAAAAAHNyPY7zvBFTvcOy   # public key, also the default
export TURNSTILE_SECRET_KEY=your-secret-key           # environment only
```

The widget is registered for the hostname `localhost`; serving the app on another host means registering that hostname in the Cloudflare dashboard first. If the secret is missing while verification is enabled, registration fails closed with `503 turnstile_unavailable` instead of letting the account through. `TURNSTILE_ENABLED=false` exists for automated tests only.

## 5. Browser extension

1. Start the API and the frontend as above.
2. Open `chrome://extensions`, enable **Developer mode**, choose **Load unpacked**, select `browser_extension/`.
3. Open the extension popup, paste an API token (Profile page shows the account; the token is issued at sign-in) and the app URL, then open any product page and press **Check this page**.

## 6. Tests

```bash
python manage.py check
python manage.py test backend.app --settings=backend.config.test_settings
python -m pytest person2_fraud_intelligence/tests -q
cd frontend && npm run build
```

## 7. Troubleshooting

| Symptom | Cause and fix |
| --- | --- |
| `connection to server at "127.0.0.1", port 5432 failed` | PostgreSQL is not running; either start the compose service or use `--settings=backend.config.sqlite_settings` |
| The verification widget does not appear | The page is not served from `localhost` / `127.0.0.1`, or `challenges.cloudflare.com` is unreachable |
| Registration returns `503 turnstile_unavailable` | `TURNSTILE_SECRET_KEY` is not set in the server environment |
| Login returns `403 email_not_verified` | Open the activation link, or use **Resend link** on the sign-in page |
| Image review finds nothing | The catalogue is empty: run `seed_demo_catalog`, or add products in the admin panel |
| `npm install` is very slow | Registry or filesystem latency; retry, or use `npm ci --prefer-offline` |
