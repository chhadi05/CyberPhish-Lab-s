"""RBAC decorators and audit-logging helper."""
from __future__ import annotations

import datetime as dt
import functools

from flask import abort, request
from flask_login import current_user

from app.extensions import db


def role_required(minimum_role: str):
    """Require the current user to hold at least `minimum_role`."""

    def decorator(view):
        @functools.wraps(view)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated:
                abort(401)
            if not current_user.is_active:
                abort(403)
            if not current_user.has_role(minimum_role):
                abort(403)
            return view(*args, **kwargs)

        return wrapper

    return decorator


def audit(action: str, target_type: str | None = None, target_id=None, detail: str | None = None):
    """Write an entry to the append-only audit log (best-effort)."""
    from app.models import AuditLog  # local import to avoid circular import

    try:
        entry = AuditLog(
            timestamp=dt.datetime.utcnow(),
            user_id=getattr(current_user, "id", None) if current_user.is_authenticated else None,
            actor_email=getattr(current_user, "email", None) if current_user.is_authenticated else None,
            action=action,
            target_type=target_type,
            target_id=str(target_id) if target_id is not None else None,
            ip=request.remote_addr if request else None,
            detail=detail,
        )
        db.session.add(entry)
        db.session.commit()
    except Exception:
        db.session.rollback()
