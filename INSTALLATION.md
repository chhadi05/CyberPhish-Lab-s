# Installation — Kali Linux / Ubuntu

CyberPhish Lab installs into a project-local Python virtual environment. It does
**not** modify your system Python, DNS, network settings or other applications,
and is fully reversible (delete the folder to remove it).

## 1. Prerequisites

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip git
```

Python 3.11 or newer is recommended.

## 2. Get the code

```bash
git clone https://github.com/chhadi05/cyberphish-lab.git
cd cyberphish-lab
```

## 3. Run the installer

```bash
chmod +x scripts/*.sh
scripts/install.sh
```

The installer will:
- create `.venv/` and install dependencies from `requirements.txt`;
- create `.env` from `.env.example` and generate a `SECRET_KEY` and `ENCRYPTION_KEY`;
- create the SQLite database and seed the 7 built-in templates.

## 4. Create the administrator

Edit `.env` and set:

```ini
ADMIN_EMAIL=you@yourorg.example
ADMIN_PASSWORD=a-strong-passphrase-12+chars
```

Then:

```bash
source .venv/bin/activate
python init_db.py      # idempotent: creates the Super Administrator
```

## 5. Start

```bash
scripts/start.sh               # gunicorn (production), http://127.0.0.1:5000
scripts/start.sh --dev         # Flask development server
```

Stop with `scripts/stop.sh` (or Ctrl+C in dev). Update with `scripts/update.sh`.

## Running as a service (optional)

Create `/etc/systemd/system/cyberphish.service`:

```ini
[Unit]
Description=CyberPhish Lab
After=network.target

[Service]
WorkingDirectory=/opt/cyberphish-lab
ExecStart=/opt/cyberphish-lab/scripts/start.sh
Restart=on-failure
User=cyberphish

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now cyberphish
```

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| `python3: command not found` | `sudo apt install -y python3 python3-venv` |
| `No module named venv` | `sudo apt install -y python3-venv` |
| `ENCRYPTION_KEY is not configured` when saving an SMTP password | Ensure `.env` has a valid `ENCRYPTION_KEY` (re-run `scripts/install.sh`). |
| Admin can't be created | Set `ADMIN_EMAIL` and a 12+ char `ADMIN_PASSWORD`, then `python init_db.py`. |
| Port 5000 in use | Change `PORT` in `.env`. |
| Links in emails point to the wrong host | Set `PUBLIC_BASE_URL` in `.env` to the reachable base URL of this server. |

> **Windows developers:** if `import sqlalchemy` fails with an Application Control
> (WDAC) error, delete the compiled extensions so SQLAlchemy uses pure Python:
> `find .venv/Lib/site-packages/sqlalchemy -name "*.pyd" -delete`. This does not
> affect Linux.
