"""Authorized awareness campaigns and per-participant enrollment tracking."""
from __future__ import annotations

import datetime as dt
import secrets

from app.extensions import db


class CampaignStatus:
    DRAFT = "draft"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    ALL = (DRAFT, ACTIVE, PAUSED, COMPLETED)


def _new_token() -> str:
    """Unique, unguessable token for a per-participant simulation link."""
    return secrets.token_urlsafe(24)


class Campaign(db.Model):
    __tablename__ = "campaigns"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)

    template_id = db.Column(db.Integer, db.ForeignKey("templates.id"), nullable=False)
    sender_id = db.Column(db.Integer, db.ForeignKey("sender_accounts.id"), nullable=True)

    status = db.Column(db.String(16), nullable=False, default=CampaignStatus.DRAFT)

    # Authorization is mandatory for every campaign.
    authorization_reference = db.Column(db.String(200), nullable=False)
    authorized_scope = db.Column(db.Text, nullable=False, default="")
    authorized_by = db.Column(db.String(200), nullable=False, default="")

    start_at = db.Column(db.DateTime, nullable=True)
    end_at = db.Column(db.DateTime, nullable=True)
    expires_at = db.Column(db.DateTime, nullable=True)

    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    created_at = db.Column(db.DateTime, default=dt.datetime.utcnow, nullable=False)

    template = db.relationship("Template", back_populates="campaigns")
    sender = db.relationship("SenderAccount", back_populates="campaigns")
    enrollments = db.relationship(
        "CampaignParticipant", back_populates="campaign", cascade="all, delete-orphan"
    )

    @property
    def is_expired(self) -> bool:
        return self.expires_at is not None and dt.datetime.utcnow() > self.expires_at

    @property
    def is_live(self) -> bool:
        return self.status == CampaignStatus.ACTIVE and not self.is_expired

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Campaign {self.name!r} [{self.status}]>"


class CampaignParticipant(db.Model):
    """A participant's enrollment in one campaign, with its tracking token."""

    __tablename__ = "campaign_participants"
    __table_args__ = (
        db.UniqueConstraint("campaign_id", "participant_id", name="uq_campaign_participant"),
    )

    id = db.Column(db.Integer, primary_key=True)
    campaign_id = db.Column(db.Integer, db.ForeignKey("campaigns.id"), nullable=False)
    participant_id = db.Column(db.Integer, db.ForeignKey("participants.id"), nullable=False)

    token = db.Column(db.String(64), unique=True, nullable=False, index=True, default=_new_token)

    email_status = db.Column(db.String(16), nullable=False, default="pending")  # pending/sent/failed
    sent_at = db.Column(db.DateTime, nullable=True)
    send_error = db.Column(db.Text, nullable=True)

    opened_at = db.Column(db.DateTime, nullable=True)       # simulation link opened
    training_viewed_at = db.Column(db.DateTime, nullable=True)
    training_completed_at = db.Column(db.DateTime, nullable=True)

    created_at = db.Column(db.DateTime, default=dt.datetime.utcnow, nullable=False)

    campaign = db.relationship("Campaign", back_populates="enrollments")
    participant = db.relationship("Participant", back_populates="enrollments")
    events = db.relationship(
        "TrackingEvent", back_populates="enrollment", cascade="all, delete-orphan"
    )

    def regenerate_token(self) -> None:
        self.token = _new_token()
