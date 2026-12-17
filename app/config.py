"""Configuration for CyberPhish Lab.

All sensitive values come from environment variables (loaded from .env in dev).
Nothing secret is hard-coded here.
"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _normalize_db_url(url: str) -> str:
    """Resolve a relative sqlite path to an absolute one under BASE_DIR.

    Keeps non-sqlite URLs (e.g. PostgreSQL) untouched.
    """
    prefix = "sqlite:///"
    if not url.startswith(prefix):
        return url
    path = url[len(prefix):]
    # Absolute already? (POSIX "/..." or Windows "X:/...")
    if path.startswith("/") or (len(path) > 1 and path[1] == ":"):
        return url
    abs_path = (BASE_DIR / path).resolve()
    return f"{prefix}{abs_path.as_posix()}"


def _bool(name: str, default: bool = False) -> bool:
    val = os.environ.get(name)
    if val is None:
        return default
    return val.strip().lower() in {"1", "true", "yes", "on"}


class Config:
    # --- Core secrets ---
    SECRET_KEY = os.environ.get("SECRET_KEY", "")
    ENCRYPTION_KEY = os.environ.get("ENCRYPTION_KEY", "")

    # --- Database ---
    SQLALCHEMY_DATABASE_URI = _normalize_db_url(
        os.environ.get("DATABASE_URL", f"sqlite:///{(BASE_DIR / 'data' / 'cyberphish.db').as_posix()}")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    # --- Networking ---
    HOST = os.environ.get("HOST", "127.0.0.1")
    PORT = int(os.environ.get("PORT", "5000"))
    PUBLIC_BASE_URL = os.environ.get("PUBLIC_BASE_URL", "http://127.0.0.1:5000").rstrip("/")

    # --- Session / cookie hardening ---
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = _bool("SESSION_COOKIE_SECURE", False)
    PERMANENT_SESSION_LIFETIME = 60 * 60 * 8  # 8 hours

    # --- CSRF (Flask-WTF) ---
    WTF_CSRF_TIME_LIMIT = None  # tie CSRF token to the session lifetime

    # --- Rate limiting ---
    RATELIMIT_STORAGE_URI = os.environ.get("RATELIMIT_STORAGE_URI", "memory://")
    RATELIMIT_DEFAULT = "400 per hour"
    RATELIMIT_HEADERS_ENABLED = True

    # --- URL analyzer ---
    VIRUSTOTAL_API_KEY = os.environ.get("VIRUSTOTAL_API_KEY", "").strip()

    # --- Gmail OAuth ---
    GOOGLE_OAUTH_CLIENT_SECRETS = os.environ.get("GOOGLE_OAUTH_CLIENT_SECRETS", "").strip()
    GOOGLE_OAUTH_REDIRECT_URI = os.environ.get(
        "GOOGLE_OAUTH_REDIRECT_URI", "http://127.0.0.1:5000/senders/gmail/oauth/callback"
    ).strip()

    # --- Seed admin (used only by init_db.py) ---
    ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "admin@example.local").strip()
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")

    # --- App constants ---
    APP_NAME = "CyberPhish Lab"
    ORG_NAME = "Cyber Secret Society"
    EMAIL_SEND_RATE_PER_MINUTE = int(os.environ.get("EMAIL_SEND_RATE_PER_MINUTE", "20"))


def validate_runtime_config(app) -> list[str]:
    """Return a list of human-readable warnings about weak/missing config."""
    warnings: list[str] = []
    if not app.config.get("SECRET_KEY") or app.config["SECRET_KEY"] == "change-me-to-a-long-random-string":
        warnings.append("SECRET_KEY is unset or default — sessions are insecure.")
    if not app.config.get("ENCRYPTION_KEY"):
        warnings.append(
            "ENCRYPTION_KEY is unset — storing SMTP/OAuth sender secrets will be refused."
        )
    if app.config.get("FLASK_ENV") == "production" and not app.config.get("SESSION_COOKIE_SECURE"):
        warnings.append("SESSION_COOKIE_SECURE is off in production — enable it behind HTTPS.")
    return warnings
