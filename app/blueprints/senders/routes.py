from __future__ import annotations

import datetime as dt

from flask import (
    abort, current_app, flash, redirect, render_template, request, session, url_for
)
from flask_login import current_user, login_required

from app.blueprints.senders import bp
from app.blueprints.senders.forms import SenderForm
from app.extensions import db
from app.models import SenderAccount
from app.models.user import Role
from app.security.crypto import EncryptionUnavailable, encrypt
from app.security.decorators import audit, role_required
from app.services import email_service

GMAIL_SCOPES = ["https://www.googleapis.com/auth/gmail.send"]


def _get_or_404(sender_id: int) -> SenderAccount:
    s = db.session.get(SenderAccount, sender_id)
    if not s:
        abort(404)
    return s


@bp.route("/")
@login_required
def index():
    senders = SenderAccount.query.order_by(SenderAccount.created_at.desc()).all()
    return render_template("senders/list.html", senders=senders)


@bp.route("/new", methods=["GET", "POST"])
@role_required(Role.CAMPAIGN_MANAGER)
def new():
    form = SenderForm()
    if form.validate_on_submit():
        s = SenderAccount(
            name=form.name.data.strip(),
            sender_type=form.sender_type.data,
            from_name=form.from_name.data or "",
            from_email=form.from_email.data.strip(),
            smtp_host=form.smtp_host.data or None,
            smtp_port=form.smtp_port.data or (465 if form.use_ssl.data else 587),
            smtp_username=form.smtp_username.data or None,
            use_starttls=form.use_starttls.data,
            use_ssl=form.use_ssl.data,
            created_by=current_user.id,
            status="unverified",
        )
        if form.sender_type.data == "smtp" and form.smtp_password.data:
            try:
                s.smtp_password_enc = encrypt(form.smtp_password.data)
            except EncryptionUnavailable as e:
                flash(str(e), "danger")
                return render_template("senders/form.html", form=form, mode="new")
        db.session.add(s)
        db.session.commit()
        audit("sender.create", "sender", s.id, detail=s.name)
        flash("Sender created. Test the connection to verify it.", "success")
        if s.sender_type == SenderAccount.TYPE_GMAIL:
            flash("Authorize this Gmail account to enable sending.", "info")
        return redirect(url_for("senders.index"))
    return render_template("senders/form.html", form=form, mode="new")


@bp.route("/<int:sender_id>/edit", methods=["GET", "POST"])
@role_required(Role.CAMPAIGN_MANAGER)
def edit(sender_id: int):
    s = _get_or_404(sender_id)
    form = SenderForm(obj=s)
    if request.method == "GET":
        form.smtp_password.data = ""  # never prefill secrets
    if form.validate_on_submit():
        s.name = form.name.data.strip()
        s.sender_type = form.sender_type.data
        s.from_name = form.from_name.data or ""
        s.from_email = form.from_email.data.strip()
        s.smtp_host = form.smtp_host.data or None
        s.smtp_port = form.smtp_port.data or s.smtp_port
        s.smtp_username = form.smtp_username.data or None
        s.use_starttls = form.use_starttls.data
        s.use_ssl = form.use_ssl.data
        if form.smtp_password.data:  # only update if a new one was entered
            try:
                s.smtp_password_enc = encrypt(form.smtp_password.data)
            except EncryptionUnavailable as e:
                flash(str(e), "danger")
                return render_template("senders/form.html", form=form, mode="edit", s=s)
        s.verified = False
        s.status = "unverified"
        db.session.commit()
        audit("sender.update", "sender", s.id)
        flash("Sender updated. Re-test the connection.", "success")
        return redirect(url_for("senders.index"))
    return render_template("senders/form.html", form=form, mode="edit", s=s)


@bp.route("/<int:sender_id>/test", methods=["POST"])
@role_required(Role.CAMPAIGN_MANAGER)
def test(sender_id: int):
    s = _get_or_404(sender_id)
    res = email_service.test_connection(s)
    s.last_tested_at = dt.datetime.utcnow()
    if res.ok:
        s.verified = True
        s.status = "verified"
        s.last_error = None
        flash("Connection succeeded — sender verified.", "success")
    else:
        s.verified = False
        s.status = "error"
        s.last_error = res.error
        flash(f"Connection failed: {res.error}", "danger")
    db.session.commit()
    audit("sender.test", "sender", s.id, detail="ok" if res.ok else "fail")
    return redirect(url_for("senders.index"))


@bp.route("/<int:sender_id>/delete", methods=["POST"])
@role_required(Role.CAMPAIGN_MANAGER)
def delete(sender_id: int):
    s = _get_or_404(sender_id)
    if s.campaigns:
        flash("This sender is attached to a campaign and cannot be deleted.", "warning")
        return redirect(url_for("senders.index"))
    name = s.name
    db.session.delete(s)
    db.session.commit()
    audit("sender.delete", "sender", sender_id, detail=name)
    flash(f"Sender '{name}' deleted.", "info")
    return redirect(url_for("senders.index"))


# --------------------------------------------------------------------------- #
# Gmail OAuth
# --------------------------------------------------------------------------- #
def _gmail_flow():
    from google_auth_oauthlib.flow import Flow

    secrets_file = current_app.config.get("GOOGLE_OAUTH_CLIENT_SECRETS")
    redirect_uri = current_app.config.get("GOOGLE_OAUTH_REDIRECT_URI")
    if not secrets_file:
        return None
    return Flow.from_client_secrets_file(
        secrets_file, scopes=GMAIL_SCOPES, redirect_uri=redirect_uri
    )


@bp.route("/<int:sender_id>/gmail/authorize")
@role_required(Role.CAMPAIGN_MANAGER)
def gmail_authorize(sender_id: int):
    s = _get_or_404(sender_id)
    if s.sender_type != SenderAccount.TYPE_GMAIL:
        abort(400)
    try:
        flow = _gmail_flow()
    except Exception as e:  # noqa: BLE001
        flash(f"Gmail OAuth is not available: {e}", "danger")
        return redirect(url_for("senders.index"))
    if flow is None:
        flash("Set GOOGLE_OAUTH_CLIENT_SECRETS in .env to enable Gmail OAuth.", "warning")
        return redirect(url_for("senders.index"))
    auth_url, state = flow.authorization_url(
        access_type="offline", include_granted_scopes="true", prompt="consent"
    )
    session["gmail_oauth_state"] = state
    session["gmail_oauth_sender"] = s.id
    return redirect(auth_url)


@bp.route("/gmail/oauth/callback")
@role_required(Role.CAMPAIGN_MANAGER)
def gmail_callback():
    sender_id = session.get("gmail_oauth_sender")
    state = session.get("gmail_oauth_state")
    if not sender_id or not state:
        flash("OAuth session expired. Start the authorization again.", "warning")
        return redirect(url_for("senders.index"))
    s = _get_or_404(sender_id)
    try:
        flow = _gmail_flow()
        flow.fetch_token(authorization_response=request.url)
        creds = flow.credentials
        s.oauth_token_enc = encrypt(creds.to_json())
        s.verified = True
        s.status = "verified"
        s.last_error = None
        s.last_tested_at = dt.datetime.utcnow()
        db.session.commit()
        audit("sender.gmail.authorized", "sender", s.id)
        flash("Gmail account authorized and verified.", "success")
    except Exception as e:  # noqa: BLE001
        flash(f"Gmail authorization failed: {e}", "danger")
    finally:
        session.pop("gmail_oauth_state", None)
        session.pop("gmail_oauth_sender", None)
    return redirect(url_for("senders.index"))
