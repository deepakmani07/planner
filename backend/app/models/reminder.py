"""Reminder model - Reminder System module."""

from datetime import datetime
from app.extensions import db

REPEAT_OPTIONS = ("none", "daily", "weekly", "monthly")
RELATED_MODULES = ("goal", "task", "planner", "calendar", "study", "work", "general")


class Reminder(db.Model):
    __tablename__ = "reminders"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(36), db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    title = db.Column(db.String(150), nullable=False)
    message = db.Column(db.Text, nullable=True)
    remind_at = db.Column(db.DateTime, nullable=False, index=True)
    repeat = db.Column(db.String(10), nullable=False, default="none")

    related_module = db.Column(db.String(20), nullable=True)  # optional link back to a productivity module
    related_id = db.Column(db.Integer, nullable=True)

    is_active = db.Column(db.Boolean, nullable=False, default=True)
    is_sent = db.Column(db.Boolean, nullable=False, default=False)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "message": self.message,
            "remind_at": self.remind_at.isoformat() if self.remind_at else None,
            "repeat": self.repeat,
            "related_module": self.related_module,
            "related_id": self.related_id,
            "is_active": self.is_active,
            "is_sent": self.is_sent,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
