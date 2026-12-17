from __future__ import annotations

import csv
import io

from flask import (
    Response, abort, flash, redirect, render_template, url_for
)
from flask_login import login_required

from app.blueprints.participants import bp
from app.blueprints.participants.forms import ImportForm, ParticipantForm
from app.extensions import db
from app.models import Participant
from app.models.user import Role
from app.security.decorators import audit, role_required
from app.security.validators import valid_email

MAX_IMPORT_ROWS = 5000


def _get_or_404(pid: int) -> Participant:
    p = db.session.get(Participant, pid)
    if not p:
        abort(404)
    return p


@bp.route("/")
@login_required
def index():
    participants = Participant.query.order_by(Participant.created_at.desc()).all()
    return render_template("participants/list.html", participants=participants)


@bp.route("/new", methods=["GET", "POST"])
@role_required(Role.CAMPAIGN_MANAGER)
def new():
    form = ParticipantForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        if Participant.query.filter_by(email=email).first():
            flash("A participant with that email already exists.", "warning")
        else:
            p = Participant(
                email=email,
                first_name=form.first_name.data or "",
                last_name=form.last_name.data or "",
                department=form.department.data or "",
                consent_reference=form.consent_reference.data or None,
                notes=form.notes.data or None,
            )
            db.session.add(p)
            db.session.commit()
            audit("participant.create", "participant", p.id, detail=email)
            flash("Participant added.", "success")
            return redirect(url_for("participants.index"))
    return render_template("participants/form.html", form=form, mode="new")


@bp.route("/<int:pid>/edit", methods=["GET", "POST"])
@role_required(Role.CAMPAIGN_MANAGER)
def edit(pid: int):
    p = _get_or_404(pid)
    form = ParticipantForm(obj=p)
    if form.validate_on_submit():
        new_email = form.email.data.strip().lower()
        clash = Participant.query.filter(
            Participant.email == new_email, Participant.id != p.id
        ).first()
        if clash:
            flash("Another participant already uses that email.", "warning")
        else:
            p.email = new_email
            p.first_name = form.first_name.data or ""
            p.last_name = form.last_name.data or ""
            p.department = form.department.data or ""
            p.consent_reference = form.consent_reference.data or None
            p.notes = form.notes.data or None
            db.session.commit()
            audit("participant.update", "participant", p.id)
            flash("Participant updated.", "success")
            return redirect(url_for("participants.index"))
    return render_template("participants/form.html", form=form, mode="edit", p=p)


@bp.route("/<int:pid>/delete", methods=["POST"])
@role_required(Role.CAMPAIGN_MANAGER)
def delete(pid: int):
    p = _get_or_404(pid)
    email = p.email
    db.session.delete(p)  # cascade removes enrollments
    db.session.commit()
    audit("participant.delete", "participant", pid, detail=email)
    flash(f"Participant '{email}' deleted.", "info")
    return redirect(url_for("participants.index"))


@bp.route("/import", methods=["GET", "POST"])
@role_required(Role.CAMPAIGN_MANAGER)
def import_csv():
    form = ImportForm()
    if form.validate_on_submit():
        raw = form.file.data.read()
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("latin-1", errors="replace")
        reader = csv.DictReader(io.StringIO(text))
        added = skipped = invalid = 0
        for i, row in enumerate(reader):
            if i >= MAX_IMPORT_ROWS:
                flash(f"Import capped at {MAX_IMPORT_ROWS} rows.", "warning")
                break
            # case-insensitive header lookup
            low = {(k or "").strip().lower(): (v or "").strip() for k, v in row.items()}
            email = low.get("email", "").lower()
            if not valid_email(email):
                invalid += 1
                continue
            if Participant.query.filter_by(email=email).first():
                skipped += 1
                continue
            db.session.add(Participant(
                email=email,
                first_name=low.get("first_name", "") or low.get("firstname", ""),
                last_name=low.get("last_name", "") or low.get("lastname", ""),
                department=low.get("department", ""),
                consent_reference=low.get("consent_reference") or None,
            ))
            added += 1
        db.session.commit()
        audit("participant.import", "participant", None,
              detail=f"added={added} skipped={skipped} invalid={invalid}")
        flash(f"Imported {added} participant(s). {skipped} duplicate(s), {invalid} invalid skipped.",
              "success")
        return redirect(url_for("participants.index"))
    return render_template("participants/import.html", form=form)


@bp.route("/export.csv")
@login_required
def export_csv():
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["email", "first_name", "last_name", "department", "consent_reference", "created_at"])
    for p in Participant.query.order_by(Participant.email).all():
        w.writerow([p.email, p.first_name, p.last_name, p.department,
                    p.consent_reference or "", p.created_at.isoformat()])
    audit("participant.export.csv", "participant", None)
    return Response(buf.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=participants.csv"})
