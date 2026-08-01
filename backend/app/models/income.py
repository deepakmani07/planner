from datetime import datetime
from app.extensions import db


class IncomeEntry(db.Model):
    __tablename__ = "income_entries"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(36), db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    source = db.Column(db.String(100), nullable=False)  # e.g. Salary, Freelance, Gift
    category = db.Column(db.String(50), nullable=False, default="other")
    amount = db.Column(db.Float, nullable=False)
    notes = db.Column(db.String(300), nullable=True)
    is_recurring = db.Column(db.Boolean, default=False)

    entry_date = db.Column(db.Date, nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "source": self.source,
            "category": self.category,
            "amount": self.amount,
            "notes": self.notes,
            "is_recurring": self.is_recurring,
            "entry_date": self.entry_date.isoformat() if self.entry_date else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
