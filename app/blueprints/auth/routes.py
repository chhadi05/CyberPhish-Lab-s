from __future__ import annotations

import datetime as dt

from flask import flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app.blueprints.auth import bp
from app.blueprints.auth.forms import ChangePasswordForm, LoginForm
from app.extensions import db, limiter
from app.models import User
from app.security.decorators import audit
from app.security.passwords import password_strength_errors


def _is_safe_next(target: str | None) -> bool:
    """Only allow same-site relative redirects (no open redirect)."""
    if not target:
        return False
    return target.startswith("/") and not target.startswith("//")


@bp.route("/login", methods=["GET", "POST"])
@limiter.limit("10 per minute; 50 per hour", methods=["POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    form = LoginForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        user = User.query.filter_by(email=email).first()
        # Constant-ish behaviour: always run a check path, generic error message.
        if user and user.is_active and user.check_password(form.password.data):
            login_user(user, remember=form.remember.data)
            user.last_login_at = dt.datetime.utcnow()
            db.session.commit()
            audit("login.success", "user", user.id)
            nxt = request.args.get("next")
            return redirect(nxt if _is_safe_next(nxt) else url_for("dashboard.index"))
        audit("login.failure", "user", getattr(user, "id", None), detail=f"email={email}")
        flash("Invalid email or password.", "danger")

    return render_template("auth/login.html", form=form)


@bp.route("/logout", methods=["POST"])
@login_required
def logout():
    audit("logout", "user", current_user.id)
    logout_user()
    flash("You have been signed out.", "info")
    return redirect(url_for("auth.login"))


@bp.route("/account/password", methods=["GET", "POST"])
@login_required
def change_password():
    form = ChangePasswordForm()
    if form.validate_on_submit():
        if not current_user.check_password(form.current_password.data):
            flash("Your current password is incorrect.", "danger")
        elif form.new_password.data != form.confirm_password.data:
            flash("New passwords do not match.", "danger")
        else:
            errs = password_strength_errors(form.new_password.data)
            if errs:
                for e in errs:
                    flash(e, "warning")
            else:
                current_user.set_password(form.new_password.data)
                db.session.commit()
                audit("password.change", "user", current_user.id)
                flash("Your password has been updated.", "success")
                return redirect(url_for("dashboard.index"))
    return render_template("auth/change_password.html", form=form)
