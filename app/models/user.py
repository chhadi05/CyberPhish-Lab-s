"""User, role-based access control, and audit logging."""
from __future__ import annotations

import datetime as dt

from flask_login import UserMixin

from app.extensions import db
from app.security.passwords import hash_password, verify_password, needs_rehash


class Role:
    """Role constants and the permission hierarchy.

    Higher rank == more privilege. A user with a given role implicitly
    satisfies any requirement at or below their rank.
    """

    SUPER_ADMIN = "super_admin"
    CAMPAIGN_MANAGER = "campaign_manager"
    SECURITY_ANALYST = "security_analyst"
    VIEWER = "viewer"

    _RANK = {
        VIEWER: 0,
        SECURITY_ANALYST: 1,
        CAMPAIGN_MANAGER: 2,
        SUPER_ADMIN: 3,
    }

    ALL = (SUPER_ADMIN, CAMPAIGN_MANAGER, SECURITY_ANALYST, VIEWER)
    LABELS = {
        SUPER_ADMIN: "Super Administrator",
        CAMPAIGN_MANAGER: "Campaign Manager",
        SECURITY_ANALYST: "Security Analyst",
        VIEWER: "Viewer",
    }

    @classmethod
    def rank(cls, role: str) -> int:
        return cls._RANK.get(role, -1)


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    full_name = db.Column(db.String(255), nullable=False, default="")
    password_hash = db.Column(db.String(512), nullable=False)
    role = db.Column(db.String(32), nullable=False, default=Role.VIEWER)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=dt.datetime.utcnow, nullable=False)
    last_login_at = db.Column(db.DateTime, nullable=True)

    # --- password helpers ---
    def set_password(self, raw: str) -> None:
        self.password_hash = hash_password(raw)

    def check_password(self, raw: str) -> bool:
        ok = verify_password(self.password_hash, raw)
        if ok and needs_rehash(self.password_hash):
            # transparently upgrade the stored hash
            self.password_hash = hash_password(raw)
            db.session.commit()
        return ok

    # --- RBAC helpers ---
    def has_role(self, minimum_role: str) -> bool:
        return Role.rank(self.role) >= Role.rank(minimum_role)

    @property
    def role_label(self) -> str:
        return Role.LABELS.get(self.role, self.role)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<User {self.email} ({self.role})>"


class AuditLog(db.Model):
    """Append-only record of security-relevant administrative actions."""

    __tablename__ = "audit_logs"

    id = db.Column(db.Integer, primary_key=True)
    timestamp = db.Column(db.DateTime, default=dt.datetime.utcnow, nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    actor_email = db.Column(db.String(255), nullable=True)
    action = db.Column(db.String(128), nullable=False)
    target_type = db.Column(db.String(64), nullable=True)
    target_id = db.Column(db.String(64), nullable=True)
    ip = db.Column(db.String(64), nullable=True)
    detail = db.Column(db.Text, nullable=True)

    user = db.relationship("User", backref="audit_logs")
