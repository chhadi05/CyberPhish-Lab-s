from flask import Blueprint

bp = Blueprint("urlanalyzer", __name__)

from app.blueprints.urlanalyzer import routes  # noqa: E402,F401
