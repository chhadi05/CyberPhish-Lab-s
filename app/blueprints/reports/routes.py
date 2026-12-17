from __future__ import annotations

from flask import Response, abort, render_template
from flask_login import login_required

from app.blueprints.reports import bp
from app.extensions import db
from app.models import Campaign
from app.security.decorators import audit
from app.services import reporting


def _get_or_404(campaign_id: int) -> Campaign:
    c = db.session.get(Campaign, campaign_id)
    if not c:
        abort(404)
    return c


@bp.route("/")
@login_required
def index():
    campaigns = Campaign.query.order_by(Campaign.created_at.desc()).all()
    return render_template("reports/index.html", campaigns=campaigns)


@bp.route("/campaign/<int:campaign_id>")
@login_required
def campaign(campaign_id: int):
    c = _get_or_404(campaign_id)
    m = reporting.campaign_metrics(c)
    funnel = {"labels": ["Sent", "Opened", "Completed"],
              "values": [m["sent"], m["opened"], m["completed"]]}
    return render_template("reports/campaign.html", c=c, m=m, funnel=funnel,
                           recommendations=reporting.recommendations(m))


@bp.route("/campaign/<int:campaign_id>/report.pdf")
@login_required
def campaign_pdf(campaign_id: int):
    c = _get_or_404(campaign_id)
    pdf = reporting.build_pdf(c)
    audit("report.export.pdf", "campaign", c.id)
    return Response(pdf, mimetype="application/pdf", headers={
        "Content-Disposition": f"attachment; filename=campaign-{c.id}-report.pdf"})
