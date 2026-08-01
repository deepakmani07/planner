"""
UserPreferences model.

One-to-one with User. Holds app-wide settings (theme, language,
notifications, timezone, daily goal) that other modules (planner,
wellness, analytics) can read but should not alter the schema of.
"""

import uuid
from datetime import datetime, timezone

from app.extensions import db


def _uuid():
    return str(uuid.uuid4())


class UserPreferences(db.Model):
    __tablename__ = "user_preferences"

    id = db.Column(db.String(36), primary_key=True, default=_uuid)
    user_id = db.Column(
        db.String(36), db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True
    )

    theme = db.Column(db.String(20), nullable=False, default="system")  # light | dark | system
    language = db.Column(db.String(10), nullable=False, default="en")
    timezone = db.Column(db.String(64), nullable=False, default="UTC")

    notifications_enabled = db.Column(db.Boolean, nullable=False, default=True)
    email_notifications = db.Column(db.Boolean, nullable=False, default=True)

    daily_goal_minutes = db.Column(db.Integer, nullable=False, default=60)

    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "theme": self.theme,
            "language": self.language,
            "timezone": self.timezone,
            "notifications_enabled": self.notifications_enabled,
            "email_notifications": self.email_notifications,
            "daily_goal_minutes": self.daily_goal_minutes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    def __repr__(self):
        return f"<UserPreferences user_id={self.user_id}>"
