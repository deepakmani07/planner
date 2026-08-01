from datetime import datetime
from app.extensions import db


class SelfCareEntry(db.Model):
    __tablename__ = "self_care_entries"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(36), db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    activity_type = db.Column(db.String(30), nullable=False)  # meditation/exercise/reading/journaling/therapy/hobby/other
    duration_minutes = db.Column(db.Integer, nullable=False, default=0)
    mood_after = db.Column(db.String(20), nullable=True)  # optional quick mood tag
    notes = db.Column(db.String(500), nullable=True)

    entry_date = db.Column(db.Date, nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "activity_type": self.activity_type,
            "duration_minutes": self.duration_minutes,
            "mood_after": self.mood_after,
            "notes": self.notes,
            "entry_date": self.entry_date.isoformat() if self.entry_date else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
