from datetime import datetime
from app.extensions import db


class MoodEntry(db.Model):
    __tablename__ = "mood_entries"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(36), db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    mood = db.Column(db.String(20), nullable=False)  # happy/sad/angry/anxious/neutral/excited/stressed
    intensity = db.Column(db.Integer, nullable=False, default=3)  # 1-5
    notes = db.Column(db.String(500), nullable=True)
    triggers = db.Column(db.String(300), nullable=True)  # optional free text tags

    entry_date = db.Column(db.Date, nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "mood": self.mood,
            "intensity": self.intensity,
            "notes": self.notes,
            "triggers": self.triggers,
            "entry_date": self.entry_date.isoformat() if self.entry_date else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
