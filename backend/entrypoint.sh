#!/bin/sh
set -e

# Wait for PostgreSQL, then apply migrations.
until python manage.py migrate --noinput; do
  echo "Database not ready, retrying in 2s..."
  sleep 2
done

python manage.py ensure_admin

if [ "${SEED_DEMO:-0}" = "1" ]; then
  python manage.py seed_demo
fi

exec gunicorn config.wsgi:application \
  --bind 0.0.0.0:8000 \
  --workers "${GUNICORN_WORKERS:-3}" \
  --timeout 120 \
  --access-logfile -
