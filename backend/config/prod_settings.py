"""Hosted-deployment settings: PostgreSQL (or DATABASE_URL), static files, SPA.

Not part of the repository history: it is uploaded with the deployment so the
application can run on a platform that serves one process for API and frontend.
"""

import os
from pathlib import Path
from urllib.parse import unquote, urlparse

from .settings import *  # noqa: F401,F403

DEBUG = False

EMAIL_VERIFICATION_REQUIRED = os.getenv("EMAIL_VERIFICATION_REQUIRED", "true").lower() == "true"

ALLOWED_HOSTS = [h.strip() for h in os.getenv("DJANGO_ALLOWED_HOSTS", "*").split(",") if h.strip()] or ["*"]

BASE = Path(BASE_DIR)  # noqa: F405
DIST = BASE / "frontend" / "dist"
STATIC_ROOT = BASE / "staticfiles"
STATICFILES_DIRS = [DIST / "assets"] if (DIST / "assets").exists() else []
STATIC_URL = "/assets/"
MEDIA_ROOT = Path(os.getenv("MEDIA_ROOT", str(BASE / "media")))
MEDIA_ROOT.mkdir(parents=True, exist_ok=True)

MIDDLEWARE = ["whitenoise.middleware.WhiteNoiseMiddleware"] + list(MIDDLEWARE)  # noqa: F405
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}

ROOT_URLCONF = "backend.config.prod_urls"

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
USE_X_FORWARDED_HOST = True
CSRF_TRUSTED_ORIGINS = [o for o in CORS_ALLOWED_ORIGINS if o.startswith("http")]  # noqa: F405


def _database_from_url(url: str) -> dict:
    parsed = urlparse(url)
    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": unquote(parsed.path.lstrip("/")),
        "USER": unquote(parsed.username or ""),
        "PASSWORD": unquote(parsed.password or ""),
        "HOST": parsed.hostname or "",
        "PORT": str(parsed.port or 5432),
        "CONN_MAX_AGE": 60,
    }


DATABASE_URL = os.getenv("DATABASE_URL") or os.getenv("POSTGRES_URL")
if DATABASE_URL:
    DATABASES = {"default": _database_from_url(DATABASE_URL)}
elif not os.getenv("POSTGRES_HOST"):
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": str(MEDIA_ROOT / "db.sqlite3")}}

# Deliver mail over HTTPS when a Brevo API key is present: hosting platforms
# that block outbound SMTP cannot reach smtp-relay.brevo.com.
if os.getenv("BREVO_API_KEY"):
    EMAIL_BACKEND = "deploy.brevo_email_backend.BrevoEmailBackend"

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": os.getenv("DJANGO_LOG_LEVEL", "INFO")},
}
