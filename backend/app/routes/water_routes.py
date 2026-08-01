from flask import Blueprint, request
from datetime import datetime

from app.extensions import db
from app.models.water import WaterEntry, WaterGoal
from app.utils.wellness_responses import success_response, error_response
from app.utils.wellness_validators import (
    ValidationError,
    validate_required_fields,
    validate_positive_number,
    validate_date_string,
    get_user_id,
)

water_bp = Blueprint("water", __name__, url_prefix="/api/water")


@water_bp.route("", methods=["GET"])
def list_entries():
    try:
        user_id = get_user_id(request.args)
        query = WaterEntry.query.filter_by(user_id=user_id)

        date_filter = request.args.get("date")
        start_date = request.args.get("start_date")
        end_date = request.args.get("end_date")

        if date_filter:
            query = query.filter(WaterEntry.entry_date == validate_date_string(date_filter))
        if start_date:
            query = query.filter(WaterEntry.entry_date >= validate_date_string(start_date, "start_date"))
        if end_date:
            query = query.filter(WaterEntry.entry_date <= validate_date_string(end_date, "end_date"))

        entries = query.order_by(WaterEntry.entry_date.desc(), WaterEntry.id.desc()).all()
        return success_response([e.to_dict() for e in entries])
    except ValidationError as e:
        return error_response(str(e), 422)
    except Exception as e:
        return error_response(f"Failed to fetch water entries: {e}", 500)


@water_bp.route("", methods=["POST"])
def create_entry():
    try:
        payload = request.get_json(force=True, silent=True) or {}
        user_id = get_user_id(payload)
        validate_required_fields(payload, ["amount_ml", "entry_date"])
        amount_ml = validate_positive_number(payload["amount_ml"], "amount_ml")
        entry_date = validate_date_string(payload["entry_date"])

        entry = WaterEntry(user_id=user_id, amount_ml=amount_ml, entry_date=entry_date)
        db.session.add(entry)
        db.session.commit()
        return success_response(entry.to_dict(), "Water entry logged.", 201)
    except ValidationError as e:
        return error_response(str(e), 422)
    except Exception as e:
        db.session.rollback()
        return error_response(f"Failed to log water entry: {e}", 500)


@water_bp.route("/<int:entry_id>", methods=["DELETE"])
def delete_entry(entry_id):
    entry = WaterEntry.query.filter_by(id=entry_id, user_id=get_user_id()).first()
    if not entry:
        return error_response("Water entry not found.", 404)
    db.session.delete(entry)
    db.session.commit()
    return success_response(None, "Water entry deleted.")


@water_bp.route("/goal", methods=["GET"])
def get_goal():
    user_id = get_user_id(request.args)
    goal = WaterGoal.query.filter_by(user_id=user_id).first()
    if not goal:
        # sensible default so the frontend always has something to render
        return success_response({"user_id": user_id, "daily_goal_ml": 2000, "updated_at": None})
    return success_response(goal.to_dict())


@water_bp.route("/goal", methods=["PUT"])
def set_goal():
    try:
        payload = request.get_json(force=True, silent=True) or {}
        user_id = get_user_id(payload)
        validate_required_fields(payload, ["daily_goal_ml"])
        daily_goal_ml = validate_positive_number(payload["daily_goal_ml"], "daily_goal_ml")

        goal = WaterGoal.query.filter_by(user_id=user_id).first()
        if not goal:
            goal = WaterGoal(user_id=user_id, daily_goal_ml=daily_goal_ml)
            db.session.add(goal)
        else:
            goal.daily_goal_ml = daily_goal_ml
            goal.updated_at = datetime.utcnow()
        db.session.commit()
        return success_response(goal.to_dict(), "Water goal updated.")
    except ValidationError as e:
        return error_response(str(e), 422)
    except Exception as e:
        db.session.rollback()
        return error_response(f"Failed to update water goal: {e}", 500)


@water_bp.route("/summary", methods=["GET"])
def daily_summary():
    try:
        user_id = get_user_id(request.args)
        date_str = request.args.get("date")
        target_date = validate_date_string(date_str) if date_str else datetime.utcnow().date()

        entries = WaterEntry.query.filter_by(user_id=user_id, entry_date=target_date).all()
        goal = WaterGoal.query.filter_by(user_id=user_id).first()
        goal_ml = goal.daily_goal_ml if goal else 2000
        total_ml = sum(e.amount_ml for e in entries)

        return success_response({
            "date": target_date.isoformat(),
            "total_ml": total_ml,
            "goal_ml": goal_ml,
            "progress_pct": round(min(total_ml / goal_ml * 100, 100), 1) if goal_ml else 0,
            "entry_count": len(entries),
        })
    except ValidationError as e:
        return error_response(str(e), 422)
    except Exception as e:
        return error_response(f"Failed to compute water summary: {e}", 500)
