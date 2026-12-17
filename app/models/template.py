"""Safe, fictional security-awareness simulation templates.

A template defines (a) a training email and (b) an EDUCATIONAL landing page.
There is deliberately NO field for a cloned login form or credential capture:
when a participant follows a simulation link they always reach an awareness
page explaining the warning signs.
"""
from __future__ import annotations

import datetime as dt

from app.extensions import db


class Template(db.Model):
    __tablename__ = "templates"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(160), nullable=False)
    category = db.Column(db.String(80), nullable=False, default="general")

    # The simulated awareness email
    subject = db.Column(db.String(255), nullable=False, default="")
    email_body = db.Column(db.Text, nullable=False, default="")  # HTML

    # Scenario metadata
    scenario = db.Column(db.Text, nullable=False, default="")
    brand_label = db.Column(db.String(120), nullable=False, default="")  # fictional brand

    # The educational landing page shown after a click
    landing_headline = db.Column(db.String(200), nullable=False,
                                 default="This was a simulated phishing test")
    landing_body = db.Column(db.Text, nullable=False, default="")  # HTML (warning signs)
    awareness_message = db.Column(db.Text, nullable=False, default="")

    is_builtin = db.Column(db.Boolean, nullable=False, default=False)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    created_at = db.Column(db.DateTime, default=dt.datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=dt.datetime.utcnow,
                           onupdate=dt.datetime.utcnow, nullable=False)

    campaigns = db.relationship("Campaign", back_populates="template")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Template {self.name!r} [{self.category}]>"
