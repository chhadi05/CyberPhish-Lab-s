"""Aggregate statistics for the dashboard and reports.

Only non-sensitive interaction metrics are computed — never credentials.
"""
from __future__ import annotations

import datetime as dt

from sqlalchemy import func

from app.extensions import db
from app.models import (
    Campaign,
    CampaignParticipant,
    CampaignStatus,
    Participant,
    TrackingEvent,
)


def _rate(num: int, den: int) -> float:
    return round((num / den) * 100.0, 1) if den else 0.0


def dashboard_overview() -> dict:
    total_campaigns = db.session.query(func.count(Campaign.id)).scalar() or 0
    active = db.session.query(func.count(Campaign.id)).filter(
        Campaign.status == CampaignStatus.ACTIVE
    ).scalar() or 0
    completed = db.session.query(func.count(Campaign.id)).filter(
        Campaign.status == CampaignStatus.COMPLETED
    ).scalar() or 0
    total_participants = db.session.query(func.count(Participant.id)).scalar() or 0

    enrollments = db.session.query(func.count(CampaignParticipant.id)).scalar() or 0
    sent = db.session.query(func.count(CampaignParticipant.id)).filter(
        CampaignParticipant.email_status == "sent"
    ).scalar() or 0
    failed = db.session.query(func.count(CampaignParticipant.id)).filter(
        CampaignParticipant.email_status == "failed"
    ).scalar() or 0
    opened = db.session.query(func.count(CampaignParticipant.id)).filter(
        CampaignParticipant.opened_at.isnot(None)
    ).scalar() or 0
    training_completed = db.session.query(func.count(CampaignParticipant.id)).filter(
        CampaignParticipant.training_completed_at.isnot(None)
    ).scalar() or 0

    return {
        "total_campaigns": total_campaigns,
        "active_campaigns": active,
        "completed_campaigns": completed,
        "total_participants": total_participants,
        "enrollments": enrollments,
        "emails_sent": sent,
        "emails_failed": failed,
        "links_opened": opened,
        "training_completed": training_completed,
        "delivery_rate": _rate(sent, sent + failed),
        "open_rate": _rate(opened, sent),
        "completion_rate": _rate(training_completed, sent),
    }


def interaction_funnel() -> dict:
    o = dashboard_overview()
    return {
        "labels": ["Emails sent", "Links opened", "Training completed"],
        "values": [o["emails_sent"], o["links_opened"], o["training_completed"]],
    }


def activity_trend(days: int = 14) -> dict:
    """Count of tracking events per day over the last `days` days."""
    since = dt.datetime.utcnow().date() - dt.timedelta(days=days - 1)
    rows = (
        db.session.query(
            func.date(TrackingEvent.timestamp).label("d"),
            func.count(TrackingEvent.id),
        )
        .filter(TrackingEvent.timestamp >= dt.datetime.combine(since, dt.time.min))
        .group_by("d")
        .all()
    )
    counts = {str(r[0]): int(r[1]) for r in rows}
    labels, values = [], []
    for i in range(days):
        day = since + dt.timedelta(days=i)
        key = day.isoformat()
        labels.append(day.strftime("%b %d"))
        values.append(counts.get(key, 0))
    return {"labels": labels, "values": values}


def recent_activity(limit: int = 10) -> list[dict]:
    rows = (
        db.session.query(TrackingEvent, CampaignParticipant, Campaign)
        .join(CampaignParticipant, TrackingEvent.enrollment_id == CampaignParticipant.id)
        .join(Campaign, CampaignParticipant.campaign_id == Campaign.id)
        .order_by(TrackingEvent.timestamp.desc())
        .limit(limit)
        .all()
    )
    out = []
    for ev, enr, camp in rows:
        out.append({
            "timestamp": ev.timestamp,
            "event_type": ev.event_type,
            "campaign": camp.name,
            "participant": enr.participant.email if enr.participant else "?",
        })
    return out


def campaign_performance() -> list[dict]:
    out = []
    for c in Campaign.query.order_by(Campaign.created_at.desc()).limit(8).all():
        total = len(c.enrollments)
        sent = sum(1 for e in c.enrollments if e.email_status == "sent")
        opened = sum(1 for e in c.enrollments if e.opened_at)
        done = sum(1 for e in c.enrollments if e.training_completed_at)
        out.append({
            "id": c.id,
            "name": c.name,
            "status": c.status,
            "participants": total,
            "sent": sent,
            "open_rate": _rate(opened, sent),
            "completion_rate": _rate(done, sent),
        })
    return out
