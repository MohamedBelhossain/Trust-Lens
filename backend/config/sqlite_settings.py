"""Local demo profile: the same application on a file-backed SQLite database.

The deployed configuration in ``backend/config/settings.py`` uses PostgreSQL.
This profile exists so the application can be started for a demo, a
screenshot session or a first look without installing a database server.
It is not a production configuration.
"""

from .settings import *  # noqa: F401,F403

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",  # noqa: F405
    }
}
