from datetime import datetime
from app.extensions import db


class HealthEntry(db.Model):
    """
    Generic health-vitals log. metric_type distinguishes what's being
    recorded (blood_pressure, heart_rate, blood_sugar, temperature,
    spo2, etc). For blood_pressure, value_secondary holds the
    diastolic reading while value holds the systolic reading.
    """
    __tablename__ = "health_entries"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(36), db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    metric_type = db.Column(db.String(30), nullable=False, index=True)
    value = db.Column(db.Float, nullable=False)
    value_secondary = db.Column(db.Float, nullable=True)  # e.g. diastolic BP
    unit = db.Column(db.String(20), nullable=False)  # mmHg, bpm, mg/dL, °C, %
    notes = db.Column(db.String(500), nullable=True)

    entry_date = db.Column(db.Date, nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "metric_type": self.metric_type,
            "value": self.value,
            "value_secondary": self.value_secondary,
            "unit": self.unit,
            "notes": self.notes,
            "entry_date": self.entry_date.isoformat() if self.entry_date else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
