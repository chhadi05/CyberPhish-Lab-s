"""Pytest fixtures: an isolated app bound to a dedicated temporary database.

DATABASE_URL is forced to a throwaway file before the app config is imported, and
the schema is reset for every test, so tests never touch the real dev database.
"""
import os
import tempfile

import pytest
from cryptography.fernet import Fernet

_TMPDB = os.path.join(tempfile.gettempdir(), "cyberphish_pytest.db").replace(os.sep, "/")

# Must be set BEFORE importing the app (config reads these at import time).
os.environ["DATABASE_URL"] = "sqlite:///" + _TMPDB
os.environ.setdefault("SECRET_KEY", "test-secret-key-for-ci-only")
os.environ.setdefault("ENCRYPTION_KEY", Fernet.generate_key().decode())
os.environ["FLASK_ENV"] = "testing"
os.environ["ADMIN_EMAIL"] = "admin@cyberphish.local"
os.environ["ADMIN_PASSWORD"] = "ChangeMe-Admin-2026"

from app import create_app  # noqa: E402
from app.extensions import db  # noqa: E402
from app.models import User, Role, Template  # noqa: E402
from app.seeds.builtin_templates import BUILTIN_TEMPLATES  # noqa: E402


@pytest.fixture()
def app():
    application = create_app()
    application.config.update(TESTING=True, WTF_CSRF_ENABLED=False, RATELIMIT_ENABLED=False)
    with application.app_context():
        db.drop_all()
        db.create_all()
        for spec in BUILTIN_TEMPLATES:
            db.session.add(Template(is_builtin=True, **spec))
        admin = User(email="admin@cyberphish.local", full_name="Admin",
                     role=Role.SUPER_ADMIN, is_active=True)
        admin.set_password("ChangeMe-Admin-2026")
        db.session.add(admin)
        db.session.commit()
    yield application
    with application.app_context():
        db.session.remove()
        db.engine.dispose()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def auth(client):
    client.post("/login", data={"email": "admin@cyberphish.local",
                                "password": "ChangeMe-Admin-2026"})
    return client
