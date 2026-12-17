from flask import Blueprint

bp = Blueprint("templates", __name__)

from app.blueprints.templates_bp import routes  # noqa: E402,F401
