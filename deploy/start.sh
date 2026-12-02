#!/bin/sh
set -e
python manage.py migrate --noinput
# Seed demo data on first boot (empty database)
if [ "$(python manage.py shell -c 'from django.contrib.auth import get_user_model; print(get_user_model().objects.exists())')" = "False" ]; then
  python manage.py seed_demo_data
fi
exec gunicorn config.wsgi:application --bind 0.0.0.0:${PORT:-8000} --workers 2 --timeout 120
