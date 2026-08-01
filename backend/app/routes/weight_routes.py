from flask import Blueprint, request
from datetime import datetime

from app.extensions import db
from app.models.weight import WeightEntry, WeightGoal
from app.utils.wellness_responses import success_response, error_response
from app.utils.wellness_validators import (
    ValidationError,
    validate_required_fields,
    validate_positive_number,
    validate_date_string,
    get_user_id,
)

weight_bp = Blueprint("weight", __name__, url_prefix="/api/weight")


@weight_bp.route("", methods=["GET"])
def list_entries():
    try:
        user_id = get_user_id(request.args)
        query = WeightEntry.query.filter_by(user_id=user_id)

        start_date = request.args.get("start_date")
        end_date = request.args.get("end_date")
        if start_date:
            query = query.filter(WeightEntry.entry_date >= validate_date_string(start_date, "start_date"))
        if end_date:
            query = query.filter(WeightEntry.entry_date <= validate_date_string(end_date, "end_date"))

        entries = query.order_by(WeightEntry.entry_date.desc()).all()
        return success_response([e.to_dict() for e in entries])
    except ValidationError as e:
        return error_response(str(e), 422)
    except Exception as e:
        return error_response(f"Failed to fetch weight entries: {e}", 500)


@weight_bp.route("", methods=["POST"])
def create_entry():
    try:
        payload = request.get_json(force=True, silent=True) or {}
        user_id = get_user_id(payload)
        validate_required_fields(payload, ["weight_kg", "entry_date"])
        weight_kg = validate_positive_number(payload["weight_kg"], "weight_kg")
        entry_date = validate_date_string(payload["entry_date"])
        body_fat_pct = (
            validate_positive_number(payload["body_fat_pct"], "body_fat_pct")
            if payload.get("body_fat_pct") not in (None, "") else None
        )
        muscle_mass_kg = (
            validate_positive_number(payload["muscle_mass_kg"], "muscle_mass_kg")
            if payload.get("muscle_mass_kg") not in (None, "") else None
        )

        entry = WeightEntry(
            user_id=user_id,
            weight_kg=weight_kg,
            body_fat_pct=body_fat_pct,
            muscle_mass_kg=muscle_mass_kg,
            notes=payload.get("notes"),
            entry_date=entry_date,
        )
        db.session.add(entry)
        db.session.commit()
        return success_response(entry.to_dict(), "Weight entry logged.", 201)
    except ValidationError as e:
        return error_response(str(e), 422)
    except Exception as e:
        db.session.rollback()
        return error_response(f"Failed to log weight entry: {e}", 500)


@weight_bp.route("/<int:entry_id>", methods=["DELETE"])
def delete_entry(entry_id):
    entry = WeightEntry.query.filter_by(id=entry_id, user_id=get_user_id()).first()
    if not entry:
        return error_response("Weight entry not found.", 404)
    db.session.delete(entry)
    db.session.commit()
    return success_response(None, "Weight entry deleted.")


@weight_bp.route("/goal", methods=["GET"])
def get_goal():
    user_id = get_user_id(request.args)
    goal = WeightGoal.query.filter_by(user_id=user_id).first()
    if not goal:
        return success_response(None, "No weight goal set.")
    return success_response(goal.to_dict())


@weight_bp.route("/goal", methods=["PUT"])
def set_goal():
    try:
        payload = request.get_json(force=True, silent=True) or {}
        user_id = get_user_id(payload)
        validate_required_fields(payload, ["target_weight_kg"])
        target_weight_kg = validate_positive_number(payload["target_weight_kg"], "target_weight_kg")
        target_date = (
            validate_date_string(payload["target_date"], "target_date")
            if payload.get("target_date") else None
        )

        goal = WeightGoal.query.filter_by(user_id=user_id).first()
        if not goal:
            goal = WeightGoal(user_id=user_id, target_weight_kg=target_weight_kg, target_date=target_date)
            db.session.add(goal)
        else:
            goal.target_weight_kg = target_weight_kg
            goal.target_date = target_date
            goal.updated_at = datetime.utcnow()
        db.session.commit()
        return success_response(goal.to_dict(), "Weight goal updated.")
    except ValidationError as e:
        return error_response(str(e), 422)
    except Exception as e:
        db.session.rollback()
        return error_response(f"Failed to update weight goal: {e}", 500)


@weight_bp.route("/progress", methods=["GET"])
def progress():
    """Compare latest weight entry against the goal."""
    try:
        user_id = get_user_id(request.args)
        latest = WeightEntry.query.filter_by(user_id=user_id).order_by(
            WeightEntry.entry_date.desc()
        ).first()
        goal = WeightGoal.query.filter_by(user_id=user_id).first()

        if not latest:
            return success_response({"message": "No weight entries logged yet."})

        data = {"current_weight_kg": latest.weight_kg, "entry_date": latest.entry_date.isoformat()}
        if goal:
            data["target_weight_kg"] = goal.target_weight_kg
            data["remaining_kg"] = round(latest.weight_kg - goal.target_weight_kg, 2)
        return success_response(data)
    except Exception as e:
        return error_response(f"Failed to compute weight progress: {e}", 500)
