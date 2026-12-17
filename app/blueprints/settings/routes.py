from __future__ import annotations

from flask import abort, flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from app.blueprints.settings import bp
from app.blueprints.settings.forms import EditUserForm, UserForm
from app.extensions import db
from app.models import AuditLog, User
from app.models.user import Role
from app.security.decorators import audit, role_required
from app.security.passwords import password_strength_errors


@bp.route("/")
@login_required
def index():
    users = User.query.order_by(User.created_at).all() if current_user.has_role(Role.SUPER_ADMIN) else []
    recent_audit = (AuditLog.query.order_by(AuditLog.timestamp.desc()).limit(25).all()
                    if current_user.has_role(Role.SECURITY_ANALYST) else [])
    return render_template("settings/index.html", users=users, recent_audit=recent_audit)


@bp.route("/users/new", methods=["GET", "POST"])
@role_required(Role.SUPER_ADMIN)
def new_user():
    form = UserForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        if User.query.filter_by(email=email).first():
            flash("A user with that email already exists.", "warning")
        else:
            errs = password_strength_errors(form.password.data)
            if errs:
                for e in errs:
                    flash(e, "warning")
            else:
                u = User(email=email, full_name=form.full_name.data or "",
                         role=form.role.data, is_active=True)
                u.set_password(form.password.data)
                db.session.add(u)
                db.session.commit()
                audit("user.create", "user", u.id, detail=f"{email} ({u.role})")
                flash("User created.", "success")
                return redirect(url_for("settings.index"))
    return render_template("settings/user_form.html", form=form, mode="new")


@bp.route("/users/<int:user_id>/edit", methods=["GET", "POST"])
@role_required(Role.SUPER_ADMIN)
def edit_user(user_id: int):
    u = db.session.get(User, user_id)
    if not u:
        abort(404)
    form = EditUserForm(obj=u)
    if form.validate_on_submit():
        # Guard: don't let an admin lock themselves out or self-demote the last admin.
        if u.id == current_user.id and (form.role.data != Role.SUPER_ADMIN or not form.is_active.data):
            admins = User.query.filter_by(role=Role.SUPER_ADMIN, is_active=True).count()
            if admins <= 1:
                flash("You cannot remove the last active Super Administrator (yourself).", "danger")
                return redirect(url_for("settings.edit_user", user_id=u.id))
        u.full_name = form.full_name.data or ""
        u.role = form.role.data
        u.is_active = form.is_active.data
        if form.new_password.data:
            errs = password_strength_errors(form.new_password.data)
            if errs:
                for e in errs:
                    flash(e, "warning")
                return render_template("settings/user_form.html", form=form, mode="edit", u=u)
            u.set_password(form.new_password.data)
            audit("user.password_reset", "user", u.id)
        db.session.commit()
        audit("user.update", "user", u.id, detail=f"{u.email} ({u.role}, active={u.is_active})")
        flash("User updated.", "success")
        return redirect(url_for("settings.index"))
    return render_template("settings/user_form.html", form=form, mode="edit", u=u)
