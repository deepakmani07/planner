"""WorkLog model - Work Tracker module."""

from datetime import datetime
from app.extensions import db

WORK_CATEGORIES = ("coding", "meeting", "planning", "review", "documentation", "other")
WORK_STATUSES = ("pending", "in_progress", "completed", "blocked")
WORK_PRIORITIES = ("low", "medium", "high")


class WorkLog(db.Model):
    __tablename__ = "work_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(36), db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    project_name = db.Column(db.String(150), nullable=False)
    task_description = db.Column(db.Text, nullable=True)
    category = db.Column(db.String(20), nullable=False, default="other")
    status = db.Column(db.String(20), nullable=False, default="pending")
    priority = db.Column(db.String(10), nullable=False, default="medium")

    work_date = db.Column(db.Date, nullable=False, index=True)
    hours_spent = db.Column(db.Float, nullable=False, default=0)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "project_name": self.project_name,
            "task_description": self.task_description,
            "category": self.category,
            "status": self.status,
            "priority": self.priority,
            "work_date": self.work_date.isoformat() if self.work_date else None,
            "hours_spent": self.hours_spent,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
