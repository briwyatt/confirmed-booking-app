#!/bin/sh
set -e

# Persistent data (DB, generated PDFs, user media) lives under /data.
# Coolify should mount a volume at /data.
export DATABASE_PATH="${DATABASE_PATH:-/data/db/db.sqlite3}"
mkdir -p "$(dirname "$DATABASE_PATH")" /data/pdfs /data/media

python manage.py migrate --noinput
python manage.py collectstatic --noinput

exec "$@"
