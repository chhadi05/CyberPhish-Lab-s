"""Shared form validators.

LenientEmail accepts internal / lab domains (e.g. admin@host.local,
user@corp.internal) which strict RFC deliverability checks reject. This suits a
training lab running on isolated VMs, while still catching obviously malformed
addresses.
"""
from __future__ import annotations

import re

from wtforms.validators import ValidationError

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def valid_email(value: str) -> bool:
    return bool(value) and bool(_EMAIL_RE.match(value.strip())) and len(value) <= 255


class LenientEmail:
    def __init__(self, message: str | None = None):
        self.message = message or "Please enter a valid email address."

    def __call__(self, form, field):
        if not valid_email(field.data or ""):
            raise ValidationError(self.message)
