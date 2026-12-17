"""Record non-sensitive simulation interactions."""
from __future__ import annotations

import datetime as dt

from app.extensions import db
from app.models import CampaignParticipant, TrackingEvent, EventType


def _trim_ua(ua: str | None) -> str | None:
    return ua[:390] if ua else None


def record_event(enrollment: CampaignParticipant, event_type: str,
                 ip: str | None = None, user_agent: str | None = None) -> None:
    db.session.add(TrackingEvent(
        enrollment_id=enrollment.id,
        event_type=event_type,
        ip=ip,
        user_agent=_trim_ua(user_agent),
    ))


def mark_opened(enrollment: CampaignParticipant, ip=None, user_agent=None) -> None:
    now = dt.datetime.utcnow()
    first = enrollment.opened_at is None
    if first:
        enrollment.opened_at = now
    if enrollment.training_viewed_at is None:
        enrollment.training_viewed_at = now
    record_event(enrollment, EventType.LINK_OPENED, ip, user_agent)
    if first:
        record_event(enrollment, EventType.TRAINING_VIEWED, ip, user_agent)
    db.session.commit()


def mark_completed(enrollment: CampaignParticipant, ip=None, user_agent=None) -> None:
    if enrollment.training_completed_at is None:
        enrollment.training_completed_at = dt.datetime.utcnow()
        record_event(enrollment, EventType.TRAINING_COMPLETED, ip, user_agent)
        db.session.commit()
