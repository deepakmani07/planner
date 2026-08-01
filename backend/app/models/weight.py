from datetime import datetime
from app.extensions import db


class WeightEntry(db.Model):
    __tablename__ = "weight_entries"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(36), db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    weight_kg = db.Column(db.Float, nullable=False)
    body_fat_pct = db.Column(db.Float, nullable=True)
    muscle_mass_kg = db.Column(db.Float, nullable=True)
    notes = db.Column(db.String(500), nullable=True)

    entry_date = db.Column(db.Date, nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "weight_kg": self.weight_kg,
            "body_fat_pct": self.body_fat_pct,
            "muscle_mass_kg": self.muscle_mass_kg,
            "notes": self.notes,
            "entry_date": self.entry_date.isoformat() if self.entry_date else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class WeightGoal(db.Model):
    """Per-user target weight goal."""
    __tablename__ = "weight_goals"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(36), db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    target_weight_kg = db.Column(db.Float, nullable=False)
    target_date = db.Column(db.Date, nullable=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "target_weight_kg": self.target_weight_kg,
            "target_date": self.target_date.isoformat() if self.target_date else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
