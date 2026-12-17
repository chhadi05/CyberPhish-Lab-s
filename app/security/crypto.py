"""Symmetric encryption for secrets at rest (SMTP passwords, OAuth tokens).

Uses Fernet (AES-128-CBC + HMAC) keyed by the ENCRYPTION_KEY env var.
Secrets are never stored or logged in plaintext.
"""
from __future__ import annotations

from flask import current_app
from cryptography.fernet import Fernet, InvalidToken


class EncryptionUnavailable(RuntimeError):
    """Raised when a secret must be stored but no ENCRYPTION_KEY is configured."""


def _fernet() -> Fernet:
    key = current_app.config.get("ENCRYPTION_KEY", "")
    if not key:
        raise EncryptionUnavailable(
            "ENCRYPTION_KEY is not configured. Generate one with "
            "`python -c \"from cryptography.fernet import Fernet; "
            "print(Fernet.generate_key().decode())\"` and set it in .env "
            "before storing sender credentials."
        )
    try:
        return Fernet(key.encode() if isinstance(key, str) else key)
    except Exception as exc:  # malformed key
        raise EncryptionUnavailable(f"ENCRYPTION_KEY is invalid: {exc}") from exc


def encrypt(plaintext: str | None) -> str | None:
    if plaintext is None or plaintext == "":
        return None
    return _fernet().encrypt(plaintext.encode()).decode()


def decrypt(token: str | None) -> str | None:
    if not token:
        return None
    try:
        return _fernet().decrypt(token.encode()).decode()
    except InvalidToken:
        return None
