"""CyberPhish Lab — Flask application factory.

A browser-based security-awareness / phishing-simulation TRAINING platform by
Cyber Secret Society (CSS). Defensive use only: fictional templates, educational
landing pages, no credential collection.
"""
from __future__ import annotations

import logging
import os

from flask import Flask, render_template

from app.config import Config, validate_runtime_config
from app.extensions import db, login_manager, csrf, limiter


def create_app(config_object: type | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_object or Config)

    _ensure_sqlite_dir(app)

    # Extensions
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)

    _register_login(app)
    _register_blueprints(app)
    _register_error_handlers(app)
    _register_context(app)

    from app.security.headers import register_security_headers
    register_security_headers(app)

    _warn_weak_config(app)
    return app


def _ensure_sqlite_dir(app: Flask) -> None:
    uri = app.config.get("SQLALCHEMY_DATABASE_URI", "")
    if uri.startswith("sqlite:///"):
        path = uri.replace("sqlite:///", "", 1)
        directory = os.path.dirname(path)
        if directory and not os.path.exists(directory):
            os.makedirs(directory, exist_ok=True)


def _register_login(app: Flask) -> None:
    from app.models import User

    @login_manager.user_loader
    def load_user(user_id: str):
        return db.session.get(User, int(user_id))


def _register_blueprints(app: Flask) -> None:
    from app.blueprints.auth import bp as auth_bp
    from app.blueprints.dashboard import bp as dashboard_bp
    from app.blueprints.campaigns import bp as campaigns_bp
    from app.blueprints.templates_bp import bp as templates_bp
    from app.blueprints.participants import bp as participants_bp
    from app.blueprints.senders import bp as senders_bp
    from app.blueprints.reports import bp as reports_bp
    from app.blueprints.urlanalyzer import bp as urlanalyzer_bp
    from app.blueprints.settings import bp as settings_bp
    from app.blueprints.docs import bp as docs_bp
    from app.blueprints.simulation import bp as simulation_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(campaigns_bp, url_prefix="/campaigns")
    app.register_blueprint(templates_bp, url_prefix="/templates")
    app.register_blueprint(participants_bp, url_prefix="/participants")
    app.register_blueprint(senders_bp, url_prefix="/senders")
    app.register_blueprint(reports_bp, url_prefix="/reports")
    app.register_blueprint(urlanalyzer_bp, url_prefix="/url-analyzer")
    app.register_blueprint(settings_bp, url_prefix="/settings")
    app.register_blueprint(docs_bp, url_prefix="/docs")
    # Public, unauthenticated educational landing pages:
    app.register_blueprint(simulation_bp, url_prefix="/s")

    # The simulation landing pages are public by design; exempt from CSRF
    # (they are GET-only awareness pages + a single training-complete POST that
    #  uses its own token, carrying no sensitive data).
    csrf.exempt(simulation_bp)


def _register_error_handlers(app: Flask) -> None:
    @app.errorhandler(400)
    def _400(e):
        return render_template("errors/error.html", code=400,
                               message="Bad request."), 400

    @app.errorhandler(401)
    def _401(e):
        return render_template("errors/error.html", code=401,
                               message="Authentication required."), 401

    @app.errorhandler(403)
    def _403(e):
        return render_template("errors/error.html", code=403,
                               message="You do not have permission to do that."), 403

    @app.errorhandler(404)
    def _404(e):
        return render_template("errors/error.html", code=404,
                               message="Page not found."), 404

    @app.errorhandler(429)
    def _429(e):
        return render_template("errors/error.html", code=429,
                               message="Too many requests. Please slow down."), 429

    @app.errorhandler(500)
    def _500(e):
        return render_template("errors/error.html", code=500,
                               message="An internal error occurred."), 500


def _register_context(app: Flask) -> None:
    @app.context_processor
    def inject_globals():
        return {
            "APP_NAME": app.config.get("APP_NAME", "CyberPhish Lab"),
            "ORG_NAME": app.config.get("ORG_NAME", "Cyber Secret Society"),
        }


def _warn_weak_config(app: Flask) -> None:
    for w in validate_runtime_config(app):
        app.logger.warning("CONFIG: %s", w)
    logging.getLogger("cyberphish").setLevel(logging.INFO)
