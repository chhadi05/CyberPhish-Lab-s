from __future__ import annotations

from flask import abort, flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from app.blueprints.templates_bp import bp
from app.blueprints.templates_bp.forms import TemplateForm
from app.extensions import db
from app.models import Template
from app.models.user import Role
from app.security.decorators import audit, role_required
from app.services.templating import render_content, sample_context


def _get_or_404(template_id: int) -> Template:
    t = db.session.get(Template, template_id)
    if not t:
        abort(404)
    return t


@bp.route("/")
@login_required
def index():
    templates = Template.query.order_by(Template.is_builtin.desc(), Template.name).all()
    return render_template("templates/list.html", templates=templates)


@bp.route("/<int:template_id>")
@login_required
def detail(template_id: int):
    t = _get_or_404(template_id)
    ctx = sample_context(t)
    return render_template(
        "templates/detail.html", t=t,
        email_preview=render_content(t.email_body, **ctx),
        subject_preview=render_content(t.subject, **ctx),
        landing_preview=render_content(t.landing_body, **ctx),
    )


@bp.route("/new", methods=["GET", "POST"])
@role_required(Role.CAMPAIGN_MANAGER)
def new():
    form = TemplateForm()
    if form.validate_on_submit():
        t = Template(is_builtin=False, created_by=current_user.id)
        form.populate_obj(t)
        db.session.add(t)
        db.session.commit()
        audit("template.create", "template", t.id, detail=t.name)
        flash("Template created.", "success")
        return redirect(url_for("templates.detail", template_id=t.id))
    return render_template("templates/form.html", form=form, mode="new")


@bp.route("/<int:template_id>/edit", methods=["GET", "POST"])
@role_required(Role.CAMPAIGN_MANAGER)
def edit(template_id: int):
    t = _get_or_404(template_id)
    if t.is_builtin:
        flash("Built-in templates are read-only. Duplicate it to customize.", "warning")
        return redirect(url_for("templates.detail", template_id=t.id))
    form = TemplateForm(obj=t)
    if form.validate_on_submit():
        form.populate_obj(t)
        db.session.commit()
        audit("template.update", "template", t.id)
        flash("Template updated.", "success")
        return redirect(url_for("templates.detail", template_id=t.id))
    return render_template("templates/form.html", form=form, mode="edit", t=t)


@bp.route("/<int:template_id>/duplicate", methods=["POST"])
@role_required(Role.CAMPAIGN_MANAGER)
def duplicate(template_id: int):
    src = _get_or_404(template_id)
    copy = Template(
        name=f"{src.name} (copy)", category=src.category, brand_label=src.brand_label,
        subject=src.subject, email_body=src.email_body, scenario=src.scenario,
        landing_headline=src.landing_headline, landing_body=src.landing_body,
        awareness_message=src.awareness_message, is_builtin=False,
        created_by=current_user.id,
    )
    db.session.add(copy)
    db.session.commit()
    audit("template.duplicate", "template", copy.id, detail=f"from {src.id}")
    flash("Template duplicated — you can now edit the copy.", "success")
    return redirect(url_for("templates.edit", template_id=copy.id))


@bp.route("/<int:template_id>/delete", methods=["POST"])
@role_required(Role.CAMPAIGN_MANAGER)
def delete(template_id: int):
    t = _get_or_404(template_id)
    if t.is_builtin:
        flash("Built-in templates cannot be deleted.", "warning")
        return redirect(url_for("templates.detail", template_id=t.id))
    if t.campaigns:
        flash("This template is in use by a campaign and cannot be deleted.", "warning")
        return redirect(url_for("templates.detail", template_id=t.id))
    name = t.name
    db.session.delete(t)
    db.session.commit()
    audit("template.delete", "template", template_id, detail=name)
    flash(f"Template '{name}' deleted.", "info")
    return redirect(url_for("templates.index"))
