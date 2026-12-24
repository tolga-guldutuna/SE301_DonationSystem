#!/usr/bin/env sh
# Runs the Django tests on Python 3.6 in a throwaway container. The project folder is mounted read-only.
set -eu
root=$(cd "$(dirname "$0")/.." && pwd)
docker run --rm -v "$root/DonationSystem:/src:ro" python:3.6-slim sh -c '
  set -e
  cp -r /src /app && cd /app && rm -f db.sqlite3
  pip install -q --disable-pip-version-check -r requirements.txt
  python manage.py makemigrations --check --dry-run
  python manage.py test
'
