from __future__ import annotations

from flask import render_template, request
from flask_login import login_required

from app.blueprints.urlanalyzer import bp
from app.extensions import limiter
from app.security.decorators import audit
from app.services import url_analyzer


@bp.route("/", methods=["GET", "POST"])
@login_required
@limiter.limit("30 per minute", methods=["POST"])
def index():
    result = None
    submitted = ""
    if request.method == "POST":
        submitted = (request.form.get("url", "") or "").strip()[:2048]
        if submitted:
            result = url_analyzer.analyze(submitted)
            audit("urlanalyzer.scan", "url", None, detail=f"risk={result['risk']}")
    return render_template("urlanalyzer/index.html", result=result, submitted=submitted)
