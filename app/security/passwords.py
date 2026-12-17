"""Password hashing using Argon2id (a modern memory-hard algorithm)."""
from __future__ import annotations

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError

# Sensible defaults; Argon2id is the default variant in argon2-cffi.
_ph = PasswordHasher(time_cost=3, memory_cost=64 * 1024, parallelism=2)

MIN_PASSWORD_LENGTH = 12


def hash_password(raw: str) -> str:
    return _ph.hash(raw)


def verify_password(stored_hash: str, raw: str) -> bool:
    try:
        return _ph.verify(stored_hash, raw)
    except (VerifyMismatchError, InvalidHashError, Exception):
        return False


def needs_rehash(stored_hash: str) -> bool:
    try:
        return _ph.check_needs_rehash(stored_hash)
    except Exception:
        return False


def password_strength_errors(raw: str) -> list[str]:
    """Return a list of policy violations ([] means acceptable)."""
    errs: list[str] = []
    if len(raw) < MIN_PASSWORD_LENGTH:
        errs.append(f"Password must be at least {MIN_PASSWORD_LENGTH} characters.")
    if not any(c.islower() for c in raw):
        errs.append("Password must contain a lowercase letter.")
    if not any(c.isupper() for c in raw):
        errs.append("Password must contain an uppercase letter.")
    if not any(c.isdigit() for c in raw):
        errs.append("Password must contain a digit.")
    return errs
