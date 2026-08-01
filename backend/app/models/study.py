"""StudySession model - Study Tracker module."""

from datetime import datetime
from app.extensions import db

STUDY_SESSION_TYPES = ("reading", "practice", "revision", "mock_test", "lecture", "other")


class StudySession(db.Model):
    __tablename__ = "study_sessions"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(36), db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    subject = db.Column(db.String(100), nullable=False)
    topic = db.Column(db.String(150), nullable=True)
    session_type = db.Column(db.String(20), nullable=False, default="reading")

    session_date = db.Column(db.Date, nullable=False, index=True)
    duration_minutes = db.Column(db.Integer, nullable=False, default=0)
    productivity_rating = db.Column(db.Integer, nullable=True)  # 1-5 self rating
    notes = db.Column(db.Text, nullable=True)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "subject": self.subject,
            "topic": self.topic,
            "session_type": self.session_type,
            "session_date": self.session_date.isoformat() if self.session_date else None,
            "duration_minutes": self.duration_minutes,
            "productivity_rating": self.productivity_rating,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
