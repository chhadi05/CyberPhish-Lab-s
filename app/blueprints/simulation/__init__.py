from flask import Blueprint

bp = Blueprint("simulation", __name__)

from app.blueprints.simulation import routes  # noqa: E402,F401
