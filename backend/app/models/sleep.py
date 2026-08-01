from datetime import datetime
from app.extensions import db


class SleepEntry(db.Model):
    __tablename__ = "sleep_entries"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(36), db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    sleep_date = db.Column(db.Date, nullable=False, index=True)  # date the sleep session belongs to
    sleep_time = db.Column(db.Time, nullable=False)
    wake_time = db.Column(db.Time, nullable=False)
    duration_hours = db.Column(db.Float, nullable=False)
    quality = db.Column(db.String(20), nullable=False, default="average")  # poor/average/good/excellent
    notes = db.Column(db.String(500), nullable=True)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "sleep_date": self.sleep_date.isoformat() if self.sleep_date else None,
            "sleep_time": self.sleep_time.strftime("%H:%M") if self.sleep_time else None,
            "wake_time": self.wake_time.strftime("%H:%M") if self.wake_time else None,
            "duration_hours": self.duration_hours,
            "quality": self.quality,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
