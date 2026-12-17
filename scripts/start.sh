#!/usr/bin/env bash
# Start CyberPhish Lab with a production WSGI server (gunicorn).
# Use --dev to run the Flask development server instead.
set -euo pipefail
cd "$(dirname "$0")/.."
# shellcheck disable=SC1091
source .venv/bin/activate

HOST=$(grep -E '^HOST=' .env 2>/dev/null | cut -d= -f2- | tr -d '[:space:]'); HOST=${HOST:-127.0.0.1}
PORT=$(grep -E '^PORT=' .env 2>/dev/null | cut -d= -f2- | tr -d '[:space:]'); PORT=${PORT:-5000}

if [ "${1:-}" = "--dev" ]; then
  echo "[*] Starting development server on ${HOST}:${PORT}"
  exec python run.py
fi

if ! command -v gunicorn >/dev/null 2>&1; then
  echo "[!] gunicorn not found; falling back to the development server."
  echo "    Install it with: pip install gunicorn"
  exec python run.py
fi

echo "[*] Starting gunicorn on ${HOST}:${PORT}"
exec gunicorn "app:create_app()" \
  --bind "${HOST}:${PORT}" \
  --workers 2 --threads 2 --timeout 60 \
  --pid .gunicorn.pid \
  --access-logfile - --error-logfile -
