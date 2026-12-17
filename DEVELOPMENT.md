# Development

## Architecture

CyberPhish Lab is a Flask application using the **application-factory** pattern.

```
cyberphish-lab/
├── app/
│   ├── __init__.py          # create_app(): extensions, blueprints, errors, headers
│   ├── config.py            # env-driven config + db URL normalization
│   ├── extensions.py        # db, login_manager, csrf, limiter singletons
│   ├── models/              # SQLAlchemy models (no credential fields anywhere)
│   ├── security/            # passwords (Argon2), crypto (Fernet), RBAC, headers, validators
│   ├── services/            # stats, tracking, links, templating, email, reporting, url_analyzer
│   ├── seeds/               # built-in fictional templates
│   ├── blueprints/          # auth, dashboard, campaigns, templates_bp, participants,
│   │                        #   senders, reports, urlanalyzer, settings, docs, simulation
│   ├── templates/           # Jinja2 templates
│   └── static/              # css/app.css, js/app.js
├── scripts/                 # install.sh, start.sh, stop.sh, update.sh
├── init_db.py               # create tables, seed templates + admin (idempotent)
├── run.py                   # dev/prod entry point
└── requirements.txt
```

### Request flow

- Admin UI blueprints are behind `@login_required` / `@role_required`.
- The **simulation** blueprint (`/s/<token>`) is public and CSRF-exempt by design;
  it only serves educational pages and records non-sensitive interaction events.

### Data model highlights

`User` (RBAC), `AuditLog`, `Template`, `Participant`, `SenderAccount`, `Campaign`,
`CampaignParticipant` (enrollment + unique token), `TrackingEvent`. There is
intentionally **no** schema for passwords/OTPs/cookies/sessions captured from
participants.

## Running locally

```bash
python -m venv .venv && source .venv/bin/activate   # (Windows: .venv\Scripts\activate)
pip install -r requirements.txt
cp .env.example .env     # set SECRET_KEY, ENCRYPTION_KEY, ADMIN_EMAIL/PASSWORD
python init_db.py
python run.py            # http://127.0.0.1:5000
```

### Windows + WDAC note

On machines with Windows Application Control (WDAC), SQLAlchemy's compiled Cython
`.pyd` files may be blocked. Delete them so pure-Python fallbacks are used:

```bash
find .venv/Lib/site-packages/sqlalchemy -name "*.pyd" -delete
```

This is a Windows-dev-box workaround only; the Kali/Ubuntu target is unaffected.

## Relationship to Zphisher (upstream)

CyberPhish Lab was commissioned as a transformation of the project at
`https://github.com/htr-tech/zphisher` (GPLv3). After inspecting it, we determined
that Zphisher is a **credential-harvesting** tool: ~45 fake login-page folders
impersonating real services, PHP backends that capture submitted credentials to
disk, and public tunneling (cloudflared/localxpose/ngrok) to expose the capture
server. **None** of that is compatible with a defensive awareness-training
platform, which by design must not clone login pages or collect credentials.

Therefore CyberPhish Lab is an **independent implementation** that shares **no
code** with Zphisher. Zphisher is credited as the inspiration (see `NOTICE`), and
this project is released under the same license (GPLv3) for consistency, though no
copyleft obligation attaches in the absence of reused code.

## Testing

Smoke tests exercise auth/RBAC, campaign lifecycle, the educational landing +
tracking, the email send path (against a local SMTP sink), CSV import/export, PDF
generation and the URL analyzer. See the project test notes / `tests/` if present.
