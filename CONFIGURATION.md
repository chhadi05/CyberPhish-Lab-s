# Configuration

All configuration is via environment variables, loaded from `.env` (never commit
`.env`; commit only `.env.example`).

## Core

| Variable | Description |
|----------|-------------|
| `FLASK_ENV` | `production` or `development`. |
| `SECRET_KEY` | Flask session signing key. Keep secret, rotate carefully. |
| `ENCRYPTION_KEY` | Fernet key encrypting SMTP passwords / OAuth tokens at rest. Required to store sender secrets. |
| `DATABASE_URL` | SQLAlchemy URL. Default SQLite; PostgreSQL supported. |
| `HOST`, `PORT` | Bind address/port. |
| `PUBLIC_BASE_URL` | External base URL participants use for simulation links. Must point only at this deployment. |
| `SESSION_COOKIE_SECURE` | `1` when served over HTTPS (recommended in production). |
| `EMAIL_SEND_RATE_PER_MINUTE` | Max training emails per minute (default 20). |

Generate secrets:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"            # SECRET_KEY
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"  # ENCRYPTION_KEY
```

## Database

- **SQLite (default):** `DATABASE_URL=sqlite:///data/cyberphish.db`
- **PostgreSQL:** uncomment `psycopg[binary]` in `requirements.txt`, then:
  `DATABASE_URL=postgresql+psycopg://user:pass@localhost:5432/cyberphish`
  Run `python init_db.py` to create tables.

## SMTP sender

In the dashboard → **Sender Accounts → New sender**, type **SMTP**:
host, port (587 STARTTLS or 465 SSL), username, password (stored encrypted),
STARTTLS/SSL toggles. Use **Test** to verify before attaching to a campaign.

## Gmail OAuth sender

1. In Google Cloud Console create an OAuth 2.0 **Web application** client with the
   scope `https://www.googleapis.com/auth/gmail.send`.
2. Add the redirect URI (default `http://127.0.0.1:5000/senders/gmail/oauth/callback`).
3. Download the client secret JSON and point `.env` at it:
   ```ini
   GOOGLE_OAUTH_CLIENT_SECRETS=/path/to/client_secret.json
   GOOGLE_OAUTH_REDIRECT_URI=http://127.0.0.1:5000/senders/gmail/oauth/callback
   ```
4. Create a Gmail sender in the dashboard, then click **Authorize** and complete
   the Google consent screen. Only the send scope is requested; the token is
   stored encrypted.

## URL Analyzer threat intelligence (optional)

Set `VIRUSTOTAL_API_KEY` to enable known-malicious lookups. Left blank, the
analyzer uses heuristics only and makes **no** outbound requests.

## Rate-limit storage (optional)

By default limits are kept in memory. For multi-process deployments set
`RATELIMIT_STORAGE_URI=redis://localhost:6379`.
