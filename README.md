# CyberPhish Lab

**A browser-based security-awareness & phishing-simulation training platform.**
Developed by **Cyber Secret Society (CSS)**.

CyberPhish Lab helps security teams, educators and organizations run **authorized**
phishing-awareness exercises. It sends simulated training emails using **fictional**
templates, and every simulation link leads to an **educational awareness page** —
never a login clone.

> ⚠️ **Defensive use only.** CyberPhish Lab is a training tool. It does **not**
> collect passwords, OTPs, cookies or session tokens, does not reproduce real
> login pages, and must only be used against participants who are authorized and
> within a documented scope. See [SECURITY.md](SECURITY.md).

---

## Features

- **Dashboard** — campaigns, participants, delivery and interaction metrics, charts.
- **Campaigns** — authorization record + scope, unique **expiring** per-participant
  links that point only at this training environment, status workflow
  (draft → active → paused → completed).
- **Templates** — 7 built-in fictional scenarios plus a full editor (email + educational
  landing page). Built-ins are read-only; duplicate to customize.
- **Sender accounts** — authenticated **SMTP** and **Gmail (OAuth)**; secrets encrypted
  at rest; connection testing; per-minute send rate limiting.
- **Participants** — CRUD, CSV import/export, consent/authorization references.
- **Reports** — per-campaign metrics, awareness funnel, recommendations; **PDF & CSV** export.
- **URL Security Analyzer** — defensive, SSRF-safe heuristic analysis (the URL is never fetched).
- **Security** — Argon2id password hashing, 4-role RBAC, CSRF protection, secure
  session cookies, security headers (CSP/HSTS/…), rate limiting, audit logging.

## Tech stack

Python (Flask app factory) · SQLAlchemy (SQLite default, PostgreSQL optional) ·
Flask-Login · Flask-WTF · Flask-Limiter · Argon2 · Jinja2 + vanilla JS + Chart.js.

Target OS: **Kali Linux** and **Ubuntu** (also runs on Windows for development).

## Quick start (Kali/Ubuntu)

```bash
cd cyberphish-lab
scripts/install.sh          # creates venv, installs deps, generates secrets, inits DB
# edit .env -> set ADMIN_EMAIL and a strong ADMIN_PASSWORD, then:
python init_db.py           # creates the Super Administrator (idempotent)
scripts/start.sh            # serves on http://127.0.0.1:5000
```

Full steps: [INSTALLATION.md](INSTALLATION.md) · configuration: [CONFIGURATION.md](CONFIGURATION.md) ·
usage: [USER_GUIDE.md](USER_GUIDE.md) · developers: [DEVELOPMENT.md](DEVELOPMENT.md).

## Documentation

| Doc | Purpose |
|-----|---------|
| [INSTALLATION.md](INSTALLATION.md) | Install on Kali/Ubuntu, prerequisites, troubleshooting |
| [CONFIGURATION.md](CONFIGURATION.md) | Environment variables, SMTP, Gmail OAuth, PostgreSQL |
| [SECURITY.md](SECURITY.md) | Security model, acceptable-use boundaries, data handling |
| [USER_GUIDE.md](USER_GUIDE.md) | Running a campaign end to end |
| [DEVELOPMENT.md](DEVELOPMENT.md) | Architecture, project layout, relationship to Zphisher |

## License & attribution

Released under the **GNU GPLv3** (see [LICENSE](LICENSE)), consistent with the
upstream project that inspired it. CyberPhish Lab is an **independent
implementation** and contains **no code** from Zphisher. See [NOTICE](NOTICE).
