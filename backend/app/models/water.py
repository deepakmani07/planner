from datetime import datetime
from app.extensions import db


class WaterEntry(db.Model):
    __tablename__ = "water_entries"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(36), db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    amount_ml = db.Column(db.Float, nullable=False)
    entry_date = db.Column(db.Date, nullable=False, index=True)
    logged_at = db.Column(db.DateTime, default=datetime.utcnow)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "amount_ml": self.amount_ml,
            "entry_date": self.entry_date.isoformat() if self.entry_date else None,
            "logged_at": self.logged_at.isoformat() if self.logged_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class WaterGoal(db.Model):
    """Per-user daily water intake goal (in ml)."""
    __tablename__ = "water_goals"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(36), db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    daily_goal_ml = db.Column(db.Float, nullable=False, default=2000)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "daily_goal_ml": self.daily_goal_ml,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
