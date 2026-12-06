#!/bin/sh
set -e
python - <<'PY'
from app import create_app
create_app(INIT_DB=True)
print("database ready")
PY
exec gunicorn --bind 0.0.0.0:8000 --workers 2 --timeout 30 wsgi:app
