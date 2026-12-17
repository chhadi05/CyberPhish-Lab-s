"""Authorized training participants.

Privacy: only the minimum fields needed to run an awareness exercise are
collected. No credentials are ever stored against a participant.
"""
from __future__ import annotations

import datetime as dt

from app.extensions import db


class Participant(db.Model):
    __tablename__ = "participants"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    first_name = db.Column(db.String(120), nullable=False, default="")
    last_name = db.Column(db.String(120), nullable=False, default="")
    department = db.Column(db.String(160), nullable=False, default="")
    notes = db.Column(db.Text, nullable=True)
    consent_reference = db.Column(db.String(160), nullable=True)
    created_at = db.Column(db.DateTime, default=dt.datetime.utcnow, nullable=False)

    enrollments = db.relationship(
        "CampaignParticipant", back_populates="participant", cascade="all, delete-orphan"
    )

    @property
    def display_name(self) -> str:
        name = f"{self.first_name} {self.last_name}".strip()
        return name or self.email

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Participant {self.email}>"
