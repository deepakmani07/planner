"""PlannerEntry model - Planner module (daily/weekly time-blocking)."""

from datetime import datetime
from app.extensions import db

PLANNER_CATEGORIES = ("study", "work", "personal", "wellness", "break", "other")


class PlannerEntry(db.Model):
    __tablename__ = "planner_entries"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(36), db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    title = db.Column(db.String(150), nullable=False)
    notes = db.Column(db.Text, nullable=True)
    category = db.Column(db.String(20), nullable=False, default="other")

    plan_date = db.Column(db.Date, nullable=False, index=True)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)

    is_completed = db.Column(db.Boolean, nullable=False, default=False)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "notes": self.notes,
            "category": self.category,
            "plan_date": self.plan_date.isoformat() if self.plan_date else None,
            "start_time": self.start_time.strftime("%H:%M") if self.start_time else None,
            "end_time": self.end_time.strftime("%H:%M") if self.end_time else None,
            "is_completed": self.is_completed,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
