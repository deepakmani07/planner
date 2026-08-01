from flask import Blueprint, request
from datetime import datetime

from app.extensions import db
from app.models.nutrition import NutritionEntry
from app.utils.wellness_responses import success_response, error_response
from app.utils.wellness_validators import (
    ValidationError,
    validate_required_fields,
    validate_positive_number,
    validate_date_string,
    validate_choice,
    validate_string_length,
    get_user_id,
)

nutrition_bp = Blueprint("nutrition", __name__, url_prefix="/api/nutrition")

MEAL_TYPES = {"breakfast", "lunch", "dinner", "snack"}


def _serialize_payload(payload):
    validate_required_fields(payload, ["food_name", "meal_type", "calories", "entry_date"])
    food_name = validate_string_length(payload["food_name"], "food_name", 1, 150)
    meal_type = validate_choice(payload["meal_type"], MEAL_TYPES, "meal_type")
    calories = validate_positive_number(payload["calories"], "calories")
    protein_g = validate_positive_number(payload.get("protein_g", 0), "protein_g")
    carbs_g = validate_positive_number(payload.get("carbs_g", 0), "carbs_g")
    fats_g = validate_positive_number(payload.get("fats_g", 0), "fats_g")
    entry_date = validate_date_string(payload["entry_date"])
    return {
        "food_name": food_name,
        "meal_type": meal_type,
        "calories": calories,
        "protein_g": protein_g,
        "carbs_g": carbs_g,
        "fats_g": fats_g,
        "quantity": payload.get("quantity"),
        "entry_date": entry_date,
        "notes": payload.get("notes"),
    }


@nutrition_bp.route("", methods=["GET"])
def list_entries():
    try:
        user_id = get_user_id(request.args)
        query = NutritionEntry.query.filter_by(user_id=user_id)

        date_filter = request.args.get("date")
        start_date = request.args.get("start_date")
        end_date = request.args.get("end_date")
        meal_type = request.args.get("meal_type")

        if date_filter:
            query = query.filter(NutritionEntry.entry_date == validate_date_string(date_filter))
        if start_date:
            query = query.filter(NutritionEntry.entry_date >= validate_date_string(start_date, "start_date"))
        if end_date:
            query = query.filter(NutritionEntry.entry_date <= validate_date_string(end_date, "end_date"))
        if meal_type:
            query = query.filter(NutritionEntry.meal_type == validate_choice(meal_type, MEAL_TYPES, "meal_type"))

        entries = query.order_by(NutritionEntry.entry_date.desc(), NutritionEntry.id.desc()).all()
        return success_response([e.to_dict() for e in entries])
    except ValidationError as e:
        return error_response(str(e), 422)
    except Exception as e:
        return error_response(f"Failed to fetch nutrition entries: {e}", 500)


@nutrition_bp.route("/<int:entry_id>", methods=["GET"])
def get_entry(entry_id):
    entry = NutritionEntry.query.filter_by(id=entry_id, user_id=get_user_id()).first()
    if not entry:
        return error_response("Nutrition entry not found.", 404)
    return success_response(entry.to_dict())


@nutrition_bp.route("", methods=["POST"])
def create_entry():
    try:
        payload = request.get_json(force=True, silent=True) or {}
        user_id = get_user_id(payload)
        data = _serialize_payload(payload)

        entry = NutritionEntry(user_id=user_id, **data)
        db.session.add(entry)
        db.session.commit()
        return success_response(entry.to_dict(), "Nutrition entry created.", 201)
    except ValidationError as e:
        return error_response(str(e), 422)
    except Exception as e:
        db.session.rollback()
        return error_response(f"Failed to create nutrition entry: {e}", 500)


@nutrition_bp.route("/<int:entry_id>", methods=["PUT"])
def update_entry(entry_id):
    entry = NutritionEntry.query.filter_by(id=entry_id, user_id=get_user_id()).first()
    if not entry:
        return error_response("Nutrition entry not found.", 404)
    try:
        payload = request.get_json(force=True, silent=True) or {}
        data = _serialize_payload({**entry.to_dict(), **payload})
        for key, value in data.items():
            setattr(entry, key, value)
        entry.updated_at = datetime.utcnow()
        db.session.commit()
        return success_response(entry.to_dict(), "Nutrition entry updated.")
    except ValidationError as e:
        return error_response(str(e), 422)
    except Exception as e:
        db.session.rollback()
        return error_response(f"Failed to update nutrition entry: {e}", 500)


@nutrition_bp.route("/<int:entry_id>", methods=["DELETE"])
def delete_entry(entry_id):
    entry = NutritionEntry.query.filter_by(id=entry_id, user_id=get_user_id()).first()
    if not entry:
        return error_response("Nutrition entry not found.", 404)
    db.session.delete(entry)
    db.session.commit()
    return success_response(None, "Nutrition entry deleted.")


@nutrition_bp.route("/summary", methods=["GET"])
def daily_summary():
    """Aggregate calories/macros for a given date (defaults to today)."""
    try:
        user_id = get_user_id(request.args)
        date_str = request.args.get("date")
        target_date = validate_date_string(date_str) if date_str else datetime.utcnow().date()

        entries = NutritionEntry.query.filter_by(user_id=user_id, entry_date=target_date).all()
        summary = {
            "date": target_date.isoformat(),
            "total_calories": sum(e.calories for e in entries),
            "total_protein_g": sum(e.protein_g or 0 for e in entries),
            "total_carbs_g": sum(e.carbs_g or 0 for e in entries),
            "total_fats_g": sum(e.fats_g or 0 for e in entries),
            "meal_count": len(entries),
        }
        return success_response(summary)
    except ValidationError as e:
        return error_response(str(e), 422)
    except Exception as e:
        return error_response(f"Failed to compute nutrition summary: {e}", 500)
