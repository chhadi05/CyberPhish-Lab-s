from flask import render_template
from flask_login import login_required

from app.blueprints.dashboard import bp
from app.services import stats


@bp.route("/")
@login_required
def index():
    return render_template(
        "dashboard/index.html",
        overview=stats.dashboard_overview(),
        funnel=stats.interaction_funnel(),
        trend=stats.activity_trend(14),
        recent=stats.recent_activity(10),
        performance=stats.campaign_performance(),
    )
