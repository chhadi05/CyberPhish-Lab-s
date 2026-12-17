from flask import Blueprint

bp = Blueprint("campaigns", __name__)

from app.blueprints.campaigns import routes  # noqa: E402,F401
