#!/usr/bin/env sh
set -eu

echo "Running Alembic database migrations..."
alembic upgrade head

if [ "${SEED_DEMO_DATA:-true}" = "true" ]; then
  echo "Seeding initial enterprise tenant dataset if missing..."
  python -m app.seed
fi

exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}" --workers "${WEB_WORKERS:-2}"
