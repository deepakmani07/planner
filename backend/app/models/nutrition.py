from datetime import datetime
from app.extensions import db


class NutritionEntry(db.Model):
    __tablename__ = "nutrition_entries"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.String(36), db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    food_name = db.Column(db.String(150), nullable=False)
    meal_type = db.Column(db.String(20), nullable=False)  # breakfast/lunch/dinner/snack
    calories = db.Column(db.Float, nullable=False, default=0)
    protein_g = db.Column(db.Float, nullable=True, default=0)
    carbs_g = db.Column(db.Float, nullable=True, default=0)
    fats_g = db.Column(db.Float, nullable=True, default=0)
    quantity = db.Column(db.String(50), nullable=True)  # e.g. "200g", "1 cup"

    entry_date = db.Column(db.Date, nullable=False, index=True)
    notes = db.Column(db.String(500), nullable=True)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "food_name": self.food_name,
            "meal_type": self.meal_type,
            "calories": self.calories,
            "protein_g": self.protein_g,
            "carbs_g": self.carbs_g,
            "fats_g": self.fats_g,
            "quantity": self.quantity,
            "entry_date": self.entry_date.isoformat() if self.entry_date else None,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
