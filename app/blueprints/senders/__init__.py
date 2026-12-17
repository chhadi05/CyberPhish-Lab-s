from flask import Blueprint

bp = Blueprint("senders", __name__)

from app.blueprints.senders import routes  # noqa: E402,F401
