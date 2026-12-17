#!/usr/bin/env bash
# Stop a CyberPhish Lab gunicorn instance started by start.sh.
set -euo pipefail
cd "$(dirname "$0")/.."

if [ -f .gunicorn.pid ]; then
  PID=$(cat .gunicorn.pid)
  if kill -0 "$PID" 2>/dev/null; then
    echo "[*] Stopping gunicorn (pid $PID)"
    kill "$PID"
    rm -f .gunicorn.pid
    echo "[*] Stopped."
  else
    echo "[=] Process $PID not running; removing stale pid file."
    rm -f .gunicorn.pid
  fi
else
  echo "[=] No .gunicorn.pid found. If you started with --dev, stop it with Ctrl+C."
fi
