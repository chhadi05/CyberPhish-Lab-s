"""Tracking events for simulation interactions.

Only non-sensitive interaction metadata is recorded. There is deliberately NO
storage of passwords, OTPs, cookies, session tokens, form field values, or any
other authentication data — those are never collected by CyberPhish Lab.
"""
from __future__ import annotations

import datetime as dt

from app.extensions import db


class EventType:
    EMAIL_SENT = "email_sent"
    LINK_OPENED = "link_opened"
    TRAINING_VIEWED = "training_viewed"
    TRAINING_COMPLETED = "training_completed"
    ALL = (EMAIL_SENT, LINK_OPENED, TRAINING_VIEWED, TRAINING_COMPLETED)


class TrackingEvent(db.Model):
    __tablename__ = "tracking_events"

    id = db.Column(db.Integer, primary_key=True)
    enrollment_id = db.Column(
        db.Integer, db.ForeignKey("campaign_participants.id"), nullable=False, index=True
    )
    event_type = db.Column(db.String(32), nullable=False)
    timestamp = db.Column(db.DateTime, default=dt.datetime.utcnow, nullable=False, index=True)

    # Non-sensitive request metadata only
    ip = db.Column(db.String(64), nullable=True)
    user_agent = db.Column(db.String(400), nullable=True)

    enrollment = db.relationship("CampaignParticipant", back_populates="events")
