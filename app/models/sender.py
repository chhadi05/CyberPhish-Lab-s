"""Authorized sender accounts (SMTP or Gmail OAuth).

Secrets (SMTP password, OAuth token JSON) are stored encrypted via
app.security.crypto and are never exposed in the dashboard, logs or reports.
"""
from __future__ import annotations

import datetime as dt

from app.extensions import db


class SenderAccount(db.Model):
    __tablename__ = "sender_accounts"

    TYPE_SMTP = "smtp"
    TYPE_GMAIL = "gmail"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(160), nullable=False)
    sender_type = db.Column(db.String(16), nullable=False, default=TYPE_SMTP)

    from_name = db.Column(db.String(160), nullable=False, default="")
    from_email = db.Column(db.String(255), nullable=False)

    # SMTP configuration
    smtp_host = db.Column(db.String(255), nullable=True)
    smtp_port = db.Column(db.Integer, nullable=True, default=587)
    smtp_username = db.Column(db.String(255), nullable=True)
    smtp_password_enc = db.Column(db.Text, nullable=True)  # encrypted
    use_starttls = db.Column(db.Boolean, nullable=False, default=True)
    use_ssl = db.Column(db.Boolean, nullable=False, default=False)

    # Gmail OAuth
    oauth_token_enc = db.Column(db.Text, nullable=True)  # encrypted token JSON

    verified = db.Column(db.Boolean, nullable=False, default=False)
    status = db.Column(db.String(32), nullable=False, default="unverified")
    last_tested_at = db.Column(db.DateTime, nullable=True)
    last_error = db.Column(db.Text, nullable=True)

    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    created_at = db.Column(db.DateTime, default=dt.datetime.utcnow, nullable=False)

    campaigns = db.relationship("Campaign", back_populates="sender")

    @property
    def is_configured(self) -> bool:
        if self.sender_type == self.TYPE_SMTP:
            return bool(self.smtp_host and self.from_email)
        return bool(self.oauth_token_enc and self.from_email)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<SenderAccount {self.name} ({self.sender_type})>"
