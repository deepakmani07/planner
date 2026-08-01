"""
Goal model - Goals module.

`user_id` is a foreign key into `users.id` (Auth module), so every goal
is scoped to the account that owns it.
"""

from datetime import datetime
from app.extensions import db

GOAL_STATUSES = ("not_started", "in_progress", "completed", "abandoned")
GOAL_PRIORITIES = ("low", "medium", "high")


class Goal(db.Model):
    __tablename__ = "goals"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(36), db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=True)
    category = db.Column(db.String(50), nullable=True)  # e.g. academic, career, health, personal
    priority = db.Column(db.String(10), nullable=False, default="medium")
    status = db.Column(db.String(20), nullable=False, default="not_started")
    progress = db.Column(db.Integer, nullable=False, default=0)  # 0-100
    target_date = db.Column(db.Date, nullable=True)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    tasks = db.relationship("Task", backref="goal", lazy=True)

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "category": self.category,
            "priority": self.priority,
            "status": self.status,
            "progress": self.progress,
            "target_date": self.target_date.isoformat() if self.target_date else None,
            "task_count": len(self.tasks) if self.tasks else 0,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
