"""Settings for the retrieval-scale benchmark.

The benchmark needs a catalogue of its own: a few hundred photographs, a throwaway
database, and images that are not the demo catalogue. It never touches the
development database.

    DJANGO_SECRET_KEY=benchmark python manage.py migrate --settings=backend.config.benchmark_settings
"""

import os

from .sqlite_settings import *  # noqa: F401,F403

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": os.environ.get("TRUSTLENS_BENCH_DB", "/tmp/trustlens-bench.sqlite3"),
    }
}

MEDIA_ROOT = os.environ.get("TRUSTLENS_BENCH_MEDIA", "/tmp/trustlens-catalogue")
