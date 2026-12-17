"""Initialise the CyberPhish Lab database.

Creates all tables, seeds the built-in training templates, and creates the
initial Super Administrator from ADMIN_EMAIL / ADMIN_PASSWORD (if not present).

Usage:
    python init_db.py
"""
from __future__ import annotations

import sys

from app import create_app
from app.extensions import db


def seed_templates():
    from app.models import Template
    from app.seeds.builtin_templates import BUILTIN_TEMPLATES

    added = 0
    for spec in BUILTIN_TEMPLATES:
        exists = Template.query.filter_by(name=spec["name"], is_builtin=True).first()
        if exists:
            continue
        db.session.add(Template(is_builtin=True, **spec))
        added += 1
    db.session.commit()
    return added


def seed_admin(app):
    from app.models import User, Role
    from app.security.passwords import password_strength_errors

    email = app.config.get("ADMIN_EMAIL", "").strip().lower()
    password = app.config.get("ADMIN_PASSWORD", "")
    if not email:
        print("  ! ADMIN_EMAIL not set; skipping admin creation.")
        return False
    if User.query.filter_by(email=email).first():
        print(f"  = Admin {email} already exists; left unchanged.")
        return False
    if not password:
        print("  ! ADMIN_PASSWORD not set; skipping admin creation.")
        print("    Set ADMIN_EMAIL and ADMIN_PASSWORD in .env, then re-run.")
        return False
    errs = password_strength_errors(password)
    if errs:
        print("  ! ADMIN_PASSWORD too weak:")
        for e in errs:
            print(f"      - {e}")
        return False

    u = User(email=email, full_name="Super Administrator", role=Role.SUPER_ADMIN, is_active=True)
    u.set_password(password)
    db.session.add(u)
    db.session.commit()
    print(f"  + Created Super Administrator: {email}")
    return True


def main():
    app = create_app()
    with app.app_context():
        print("Creating tables...")
        db.create_all()
        print("Seeding built-in templates...")
        n = seed_templates()
        print(f"  + {n} new template(s) added.")
        print("Seeding administrator...")
        seed_admin(app)
        print("Done.")


if __name__ == "__main__":
    sys.exit(main())
