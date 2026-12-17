#!/usr/bin/env bash
# CyberPhish Lab — installer for Kali Linux / Ubuntu.
# Safe & reversible: uses a project-local virtualenv, never modifies system
# Python, DNS, network or unrelated applications. Remove by deleting this folder.
set -euo pipefail
cd "$(dirname "$0")/.."

echo "[*] CyberPhish Lab installer"

if ! command -v python3 >/dev/null 2>&1; then
  echo "[!] python3 is required. On Kali/Ubuntu: sudo apt install -y python3 python3-venv python3-pip"
  exit 1
fi

PYVER=$(python3 -c 'import sys;print(f"{sys.version_info.major}.{sys.version_info.minor}")')
echo "[*] Using Python ${PYVER}"

echo "[*] Creating virtual environment (.venv)"
python3 -m venv .venv
# shellcheck disable=SC1091
source .venv/bin/activate

echo "[*] Installing dependencies"
pip install --upgrade pip >/dev/null
pip install -r requirements.txt

if [ ! -f .env ]; then
  echo "[*] Creating .env from template and generating secrets"
  cp .env.example .env
  python - <<'PY'
import re, secrets
from cryptography.fernet import Fernet
p = ".env"
s = open(p).read()
s = re.sub(r'^SECRET_KEY=.*$', 'SECRET_KEY=' + secrets.token_urlsafe(48), s, flags=re.M)
s = re.sub(r'^ENCRYPTION_KEY=.*$', 'ENCRYPTION_KEY=' + Fernet.generate_key().decode(), s, flags=re.M)
open(p, "w").write(s)
print("    generated SECRET_KEY and ENCRYPTION_KEY")
PY
  echo "[!] IMPORTANT: edit .env and set ADMIN_EMAIL and a strong ADMIN_PASSWORD"
  echo "    (min 12 chars incl. upper, lower, digit), then re-run this script or 'python init_db.py'."
else
  echo "[=] .env already exists; leaving it unchanged."
fi

mkdir -p data
echo "[*] Initialising database"
python init_db.py

echo ""
echo "[*] Install complete."
echo "    Start:  scripts/start.sh"
echo "    Stop:   scripts/stop.sh"
echo "    Update: scripts/update.sh"
