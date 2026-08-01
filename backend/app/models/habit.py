from datetime import datetime
from app.extensions import db


class Habit(db.Model):
    __tablename__ = "habits"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(36), db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.String(500), nullable=True)
    frequency = db.Column(db.String(20), nullable=False, default="daily")  # daily/weekly
    target_per_period = db.Column(db.Integer, nullable=False, default=1)

    current_streak = db.Column(db.Integer, nullable=False, default=0)
    longest_streak = db.Column(db.Integer, nullable=False, default=0)
    is_active = db.Column(db.Boolean, default=True)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    logs = db.relationship(
        "HabitLog", backref="habit", cascade="all, delete-orphan", lazy=True
    )

    def to_dict(self, include_logs=False):
        data = {
            "id": self.id,
            "user_id": self.user_id,
            "name": self.name,
            "description": self.description,
            "frequency": self.frequency,
            "target_per_period": self.target_per_period,
            "current_streak": self.current_streak,
            "longest_streak": self.longest_streak,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_logs:
            data["logs"] = [log.to_dict() for log in self.logs]
        return data


class HabitLog(db.Model):
    """A single completion/check-in record for a habit on a given date."""
    __tablename__ = "habit_logs"

    id = db.Column(db.Integer, primary_key=True)
    habit_id = db.Column(db.Integer, db.ForeignKey("habits.id"), nullable=False, index=True)
    log_date = db.Column(db.Date, nullable=False, index=True)
    completed = db.Column(db.Boolean, default=True)
    notes = db.Column(db.String(300), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (
        db.UniqueConstraint("habit_id", "log_date", name="uq_habit_log_per_day"),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "habit_id": self.habit_id,
            "log_date": self.log_date.isoformat() if self.log_date else None,
            "completed": self.completed,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
