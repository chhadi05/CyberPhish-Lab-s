from __future__ import annotations

import csv
import datetime as dt
import io

from flask import (
    Response, abort, flash, redirect, render_template, request, url_for
)
from flask_login import current_user, login_required

from app.blueprints.campaigns import bp
from app.blueprints.campaigns.forms import CampaignForm
from app.extensions import db
from app.models import (
    Campaign, CampaignParticipant, CampaignStatus, Participant, SenderAccount, Template
)
from app.models.user import Role
from app.security.decorators import audit, role_required
from app.services import email_service
from app.services.links import simulation_link


def _populate_choices(form: CampaignForm):
    templates = Template.query.order_by(Template.name).all()
    form.template_id.choices = [(t.id, t.name) for t in templates]
    senders = SenderAccount.query.order_by(SenderAccount.name).all()
    form.sender_id.choices = [(0, "— none (configure later) —")] + [
        (s.id, f"{s.name} <{s.from_email}>") for s in senders
    ]


def _get_or_404(campaign_id: int) -> Campaign:
    c = db.session.get(Campaign, campaign_id)
    if not c:
        abort(404)
    return c


@bp.route("/")
@login_required
def index():
    campaigns = Campaign.query.order_by(Campaign.created_at.desc()).all()
    return render_template("campaigns/list.html", campaigns=campaigns)


@bp.route("/new", methods=["GET", "POST"])
@role_required(Role.CAMPAIGN_MANAGER)
def new():
    form = CampaignForm()
    _populate_choices(form)
    if form.validate_on_submit():
        c = Campaign(
            name=form.name.data.strip(),
            description=form.description.data,
            template_id=form.template_id.data,
            sender_id=form.sender_id.data or None,
            authorization_reference=form.authorization_reference.data.strip(),
            authorized_by=form.authorized_by.data.strip(),
            authorized_scope=form.authorized_scope.data.strip(),
            start_at=form.start_at.data,
            end_at=form.end_at.data,
            expires_at=form.expires_at.data,
            status=CampaignStatus.DRAFT,
            created_by=current_user.id,
        )
        db.session.add(c)
        db.session.commit()
        audit("campaign.create", "campaign", c.id, detail=c.name)
        flash("Campaign created. Add participants, then activate it.", "success")
        return redirect(url_for("campaigns.detail", campaign_id=c.id))
    return render_template("campaigns/form.html", form=form, mode="new")


@bp.route("/<int:campaign_id>")
@login_required
def detail(campaign_id: int):
    c = _get_or_404(campaign_id)
    assigned_ids = {e.participant_id for e in c.enrollments}
    available = (
        Participant.query.filter(~Participant.id.in_(assigned_ids))
        .order_by(Participant.email).all()
        if assigned_ids else Participant.query.order_by(Participant.email).all()
    )
    links = {e.id: simulation_link(e.token) for e in c.enrollments}
    return render_template(
        "campaigns/detail.html", c=c, available=available, links=links,
        CampaignStatus=CampaignStatus,
    )


@bp.route("/<int:campaign_id>/edit", methods=["GET", "POST"])
@role_required(Role.CAMPAIGN_MANAGER)
def edit(campaign_id: int):
    c = _get_or_404(campaign_id)
    form = CampaignForm(obj=c)
    _populate_choices(form)
    if request.method == "GET":
        form.sender_id.data = c.sender_id or 0
    if form.validate_on_submit():
        form.populate_obj(c)
        c.sender_id = form.sender_id.data or None
        db.session.commit()
        audit("campaign.update", "campaign", c.id)
        flash("Campaign updated.", "success")
        return redirect(url_for("campaigns.detail", campaign_id=c.id))
    return render_template("campaigns/form.html", form=form, mode="edit", c=c)


@bp.route("/<int:campaign_id>/status", methods=["POST"])
@role_required(Role.CAMPAIGN_MANAGER)
def set_status(campaign_id: int):
    c = _get_or_404(campaign_id)
    target = request.form.get("status", "")
    if target not in CampaignStatus.ALL:
        abort(400)
    if target == CampaignStatus.ACTIVE:
        if not c.enrollments:
            flash("Add at least one participant before activating.", "warning")
            return redirect(url_for("campaigns.detail", campaign_id=c.id))
        if c.expires_at and c.expires_at <= dt.datetime.utcnow():
            flash("Set a future expiry date before activating.", "warning")
            return redirect(url_for("campaigns.detail", campaign_id=c.id))
    c.status = target
    db.session.commit()
    audit(f"campaign.status.{target}", "campaign", c.id)
    flash(f"Campaign is now {target}.", "success")
    return redirect(url_for("campaigns.detail", campaign_id=c.id))


@bp.route("/<int:campaign_id>/participants", methods=["POST"])
@role_required(Role.CAMPAIGN_MANAGER)
def assign_participants(campaign_id: int):
    c = _get_or_404(campaign_id)
    ids = request.form.getlist("participant_ids", type=int)
    existing = {e.participant_id for e in c.enrollments}
    added = 0
    for pid in ids:
        if pid in existing:
            continue
        if not db.session.get(Participant, pid):
            continue
        db.session.add(CampaignParticipant(campaign_id=c.id, participant_id=pid))
        added += 1
    db.session.commit()
    audit("campaign.participants.add", "campaign", c.id, detail=f"+{added}")
    flash(f"Added {added} participant(s).", "success")
    return redirect(url_for("campaigns.detail", campaign_id=c.id))


@bp.route("/<int:campaign_id>/enrollment/<int:enr_id>/remove", methods=["POST"])
@role_required(Role.CAMPAIGN_MANAGER)
def remove_enrollment(campaign_id: int, enr_id: int):
    c = _get_or_404(campaign_id)
    enr = db.session.get(CampaignParticipant, enr_id)
    if not enr or enr.campaign_id != c.id:
        abort(404)
    db.session.delete(enr)
    db.session.commit()
    audit("campaign.participants.remove", "campaign", c.id)
    flash("Participant removed from campaign.", "info")
    return redirect(url_for("campaigns.detail", campaign_id=c.id))


@bp.route("/<int:campaign_id>/enrollment/<int:enr_id>/regenerate", methods=["POST"])
@role_required(Role.CAMPAIGN_MANAGER)
def regenerate_link(campaign_id: int, enr_id: int):
    c = _get_or_404(campaign_id)
    enr = db.session.get(CampaignParticipant, enr_id)
    if not enr or enr.campaign_id != c.id:
        abort(404)
    enr.regenerate_token()
    db.session.commit()
    audit("campaign.link.regenerate", "campaign", c.id)
    flash("Simulation link regenerated.", "success")
    return redirect(url_for("campaigns.detail", campaign_id=c.id))


@bp.route("/<int:campaign_id>/send", methods=["POST"])
@role_required(Role.CAMPAIGN_MANAGER)
def send_emails(campaign_id: int):
    c = _get_or_404(campaign_id)
    summary = email_service.send_campaign(c)
    if summary.get("error"):
        flash(summary["error"], "warning")
    else:
        flash(
            f"Send complete — {summary['sent']} sent, {summary['failed']} failed, "
            f"{summary['skipped']} skipped.",
            "success" if summary["failed"] == 0 else "warning",
        )
    audit("campaign.send", "campaign", c.id, detail=str(summary))
    return redirect(url_for("campaigns.detail", campaign_id=c.id))


@bp.route("/<int:campaign_id>/delete", methods=["POST"])
@role_required(Role.CAMPAIGN_MANAGER)
def delete(campaign_id: int):
    c = _get_or_404(campaign_id)
    name = c.name
    db.session.delete(c)
    db.session.commit()
    audit("campaign.delete", "campaign", campaign_id, detail=name)
    flash(f"Campaign '{name}' deleted.", "info")
    return redirect(url_for("campaigns.index"))


@bp.route("/<int:campaign_id>/export.csv")
@login_required
def export_csv(campaign_id: int):
    c = _get_or_404(campaign_id)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["participant_email", "name", "department", "email_status",
                "sent_at", "opened_at", "training_completed_at"])
    for e in c.enrollments:
        p = e.participant
        w.writerow([
            p.email if p else "", p.display_name if p else "",
            p.department if p else "", e.email_status,
            e.sent_at.isoformat() if e.sent_at else "",
            e.opened_at.isoformat() if e.opened_at else "",
            e.training_completed_at.isoformat() if e.training_completed_at else "",
        ])
    audit("campaign.export.csv", "campaign", c.id)
    fname = f"campaign-{c.id}-report.csv"
    return Response(
        buf.getvalue(), mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={fname}"},
    )
