#!/usr/bin/env bash
# Update CyberPhish Lab: pull latest code, refresh dependencies, migrate DB.
set -euo pipefail
cd "$(dirname "$0")/.."

echo "[*] Updating CyberPhish Lab"
if [ -d .git ]; then
  git pull --ff-only || echo "[!] git pull skipped/failed; continuing with local code."
fi
# shellcheck disable=SC1091
source .venv/bin/activate
pip install --upgrade pip >/dev/null
pip install -r requirements.txt
# init_db.py is idempotent: creates any new tables and seeds missing templates.
python init_db.py
echo "[*] Update complete. Restart with: scripts/stop.sh && scripts/start.sh"
