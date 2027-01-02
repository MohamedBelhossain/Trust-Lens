#!/usr/bin/env bash
set -e
cd /app
python manage.py migrate --noinput
python manage.py seed_demo_catalog --per-category 2 || true
exec gunicorn backend.config.wsgi:application --bind 0.0.0.0:"${PORT:-8080}" --workers 1 --threads 4 --timeout 180 --access-logfile -
