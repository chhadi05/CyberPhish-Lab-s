from flask import Blueprint

bp = Blueprint("participants", __name__)

from app.blueprints.participants import routes  # noqa: E402,F401
