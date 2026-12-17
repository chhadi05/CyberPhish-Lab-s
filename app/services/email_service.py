"""Email delivery for authorized awareness campaigns.

Supports authenticated SMTP and Gmail (OAuth). Secrets are decrypted only in
memory at send time and are never logged. Delivery respects a configurable
per-minute rate limit and records non-sensitive status only.
"""
from __future__ import annotations

import base64
import smtplib
import time
from email.message import EmailMessage
from email.utils import formataddr

from flask import current_app

from app.extensions import db
from app.models import SenderAccount
from app.security.crypto import decrypt
from app.services.links import simulation_link
from app.services.templating import render_content


class SendResult:
    def __init__(self, ok: bool, error: str | None = None):
        self.ok = ok
        self.error = error


def _build_message(sender: SenderAccount, to_email: str, subject: str, html_body: str) -> EmailMessage:
    msg = EmailMessage()
    msg["From"] = formataddr((sender.from_name or sender.from_email, sender.from_email))
    msg["To"] = to_email
    msg["Subject"] = subject
    # Mark simulated training mail so recipients' systems/admins can identify it.
    msg["X-CyberPhish-Simulation"] = "true"
    msg["Auto-Submitted"] = "auto-generated"
    msg.set_content(
        "This is a security-awareness training email. View it in an HTML-capable client."
    )
    msg.add_alternative(html_body, subtype="html")
    return msg


# --------------------------------------------------------------------------- #
# SMTP
# --------------------------------------------------------------------------- #
def _send_smtp(sender: SenderAccount, msg: EmailMessage, timeout: int = 20) -> SendResult:
    password = decrypt(sender.smtp_password_enc)
    host, port = sender.smtp_host, sender.smtp_port or 587
    try:
        if sender.use_ssl:
            server = smtplib.SMTP_SSL(host, port, timeout=timeout)
        else:
            server = smtplib.SMTP(host, port, timeout=timeout)
        with server:
            server.ehlo()
            if sender.use_starttls and not sender.use_ssl:
                server.starttls()
                server.ehlo()
            if sender.smtp_username:
                server.login(sender.smtp_username, password or "")
            server.send_message(msg)
        return SendResult(True)
    except Exception as exc:  # noqa: BLE001
        return SendResult(False, f"{type(exc).__name__}: {exc}")


# --------------------------------------------------------------------------- #
# Gmail (OAuth)
# --------------------------------------------------------------------------- #
def _gmail_credentials(sender: SenderAccount):
    import json
    from google.oauth2.credentials import Credentials

    raw = decrypt(sender.oauth_token_enc)
    if not raw:
        return None
    data = json.loads(raw)
    creds = Credentials.from_authorized_user_info(data)
    return creds


def _send_gmail(sender: SenderAccount, msg: EmailMessage) -> SendResult:
    try:
        from googleapiclient.discovery import build
        from google.auth.transport.requests import Request

        creds = _gmail_credentials(sender)
        if creds is None:
            return SendResult(False, "Gmail account is not authorized.")
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
            _store_gmail_creds(sender, creds)
        service = build("gmail", "v1", credentials=creds, cache_discovery=False)
        raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
        service.users().messages().send(userId="me", body={"raw": raw}).execute()
        return SendResult(True)
    except Exception as exc:  # noqa: BLE001
        return SendResult(False, f"{type(exc).__name__}: {exc}")


def _store_gmail_creds(sender: SenderAccount, creds) -> None:
    from app.security.crypto import encrypt
    sender.oauth_token_enc = encrypt(creds.to_json())
    db.session.commit()


# --------------------------------------------------------------------------- #
# Public API
# --------------------------------------------------------------------------- #
def send_one(sender: SenderAccount, to_email: str, subject: str, html_body: str) -> SendResult:
    if sender.sender_type == SenderAccount.TYPE_GMAIL:
        return _send_gmail(sender, _build_message(sender, to_email, subject, html_body))
    return _send_smtp(sender, _build_message(sender, to_email, subject, html_body))


def test_connection(sender: SenderAccount) -> SendResult:
    """Verify the sender can authenticate, without sending mail."""
    if sender.sender_type == SenderAccount.TYPE_GMAIL:
        creds = _gmail_credentials(sender)
        if creds is None:
            return SendResult(False, "Gmail account is not authorized yet.")
        return SendResult(True)
    password = decrypt(sender.smtp_password_enc)
    try:
        if sender.use_ssl:
            server = smtplib.SMTP_SSL(sender.smtp_host, sender.smtp_port or 465, timeout=15)
        else:
            server = smtplib.SMTP(sender.smtp_host, sender.smtp_port or 587, timeout=15)
        with server:
            server.ehlo()
            if sender.use_starttls and not sender.use_ssl:
                server.starttls()
                server.ehlo()
            if sender.smtp_username:
                server.login(sender.smtp_username, password or "")
        return SendResult(True)
    except Exception as exc:  # noqa: BLE001
        return SendResult(False, f"{type(exc).__name__}: {exc}")


def send_campaign(campaign) -> dict:
    """Send the training email to every pending enrollment in a campaign.

    Returns a summary dict. Only sends when the campaign is live and has a
    configured, verified sender. Each send updates the enrollment's status.
    """
    import datetime as dt

    sender = campaign.sender
    summary = {"attempted": 0, "sent": 0, "failed": 0, "skipped": 0, "error": None}
    if sender is None or not sender.is_configured:
        summary["error"] = "No configured sender account is attached to this campaign."
        return summary
    if not campaign.is_live:
        summary["error"] = "Campaign must be active (and not expired) to send."
        return summary

    tmpl = campaign.template
    rate = max(1, int(current_app.config.get("EMAIL_SEND_RATE_PER_MINUTE", 20)))
    interval = 60.0 / rate

    first = True
    for enr in campaign.enrollments:
        if enr.email_status == "sent":
            summary["skipped"] += 1
            continue
        p = enr.participant
        if not p:
            summary["skipped"] += 1
            continue
        summary["attempted"] += 1
        link = simulation_link(enr.token)
        ctx = dict(first_name=p.first_name, last_name=p.last_name,
                   brand=tmpl.brand_label, link=link)
        subject = render_content(tmpl.subject, **ctx)
        html = render_content(tmpl.email_body, **ctx)

        if not first:
            time.sleep(interval)
        first = False

        res = send_one(sender, p.email, subject, html)
        if res.ok:
            enr.email_status = "sent"
            enr.sent_at = dt.datetime.utcnow()
            enr.send_error = None
            summary["sent"] += 1
            from app.services.tracking import record_event
            from app.models import EventType
            record_event(enr, EventType.EMAIL_SENT)
        else:
            enr.email_status = "failed"
            enr.send_error = res.error
            summary["failed"] += 1
        db.session.commit()

    return summary
