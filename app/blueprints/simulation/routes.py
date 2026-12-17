"""Public, unauthenticated simulation landing pages.

A simulation link (/s/<token>) ALWAYS leads to an educational awareness page.
No login form is ever shown and no credentials, form values, cookies or tokens
are collected from the participant.
"""
from __future__ import annotations

from flask import abort, render_template, request

from app.blueprints.simulation import bp
from app.extensions import limiter
from app.models import CampaignParticipant
from app.services import tracking


def _resolve(token: str) -> CampaignParticipant | None:
    enr = CampaignParticipant.query.filter_by(token=token).first()
    if not enr:
        return None
    campaign = enr.campaign
    # Link is only valid while the campaign is live and not expired.
    if campaign is None or not campaign.is_live:
        return None
    return enr


@bp.route("/<token>")
@limiter.limit("60 per minute")
def landing(token: str):
    enr = _resolve(token)
    if not enr:
        return render_template("simulation/invalid.html"), 404
    tracking.mark_opened(enr, request.remote_addr, request.headers.get("User-Agent"))
    tmpl = enr.campaign.template
    return render_template(
        "simulation/landing.html",
        enrollment=enr,
        template=tmpl,
        completed=enr.training_completed_at is not None,
    )


@bp.route("/<token>/complete", methods=["POST"])
@limiter.limit("30 per minute")
def complete(token: str):
    enr = _resolve(token)
    if not enr:
        abort(404)
    tracking.mark_completed(enr, request.remote_addr, request.headers.get("User-Agent"))
    tmpl = enr.campaign.template
    return render_template(
        "simulation/landing.html", enrollment=enr, template=tmpl, completed=True
    )
