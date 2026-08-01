from flask import Blueprint, request
from datetime import datetime, timedelta

from app.extensions import db
from app.models.habit import Habit, HabitLog
from app.utils.wellness_responses import success_response, error_response
from app.utils.wellness_validators import (
    ValidationError,
    validate_required_fields,
    validate_int,
    validate_date_string,
    validate_choice,
    validate_string_length,
    get_user_id,
)

habit_bp = Blueprint("habit", __name__, url_prefix="/api/habits")

FREQUENCIES = {"daily", "weekly"}


@habit_bp.route("", methods=["GET"])
def list_habits():
    try:
        user_id = get_user_id(request.args)
        query = Habit.query.filter_by(user_id=user_id)
        if request.args.get("active_only") == "true":
            query = query.filter_by(is_active=True)
        habits = query.order_by(Habit.created_at.desc()).all()
        return success_response([h.to_dict() for h in habits])
    except Exception as e:
        return error_response(f"Failed to fetch habits: {e}", 500)


@habit_bp.route("/<int:habit_id>", methods=["GET"])
def get_habit(habit_id):
    habit = Habit.query.filter_by(id=habit_id, user_id=get_user_id()).first()
    if not habit:
        return error_response("Habit not found.", 404)
    return success_response(habit.to_dict(include_logs=True))


@habit_bp.route("", methods=["POST"])
def create_habit():
    try:
        payload = request.get_json(force=True, silent=True) or {}
        user_id = get_user_id(payload)
        validate_required_fields(payload, ["name"])
        name = validate_string_length(payload["name"], "name", 1, 150)
        frequency = validate_choice(payload.get("frequency", "daily"), FREQUENCIES, "frequency")
        target_per_period = validate_int(payload.get("target_per_period", 1), "target_per_period", 1, 100)

        habit = Habit(
            user_id=user_id,
            name=name,
            description=payload.get("description"),
            frequency=frequency,
            target_per_period=target_per_period,
        )
        db.session.add(habit)
        db.session.commit()
        return success_response(habit.to_dict(), "Habit created.", 201)
    except ValidationError as e:
        return error_response(str(e), 422)
    except Exception as e:
        db.session.rollback()
        return error_response(f"Failed to create habit: {e}", 500)


@habit_bp.route("/<int:habit_id>", methods=["PUT"])
def update_habit(habit_id):
    habit = Habit.query.filter_by(id=habit_id, user_id=get_user_id()).first()
    if not habit:
        return error_response("Habit not found.", 404)
    try:
        payload = request.get_json(force=True, silent=True) or {}
        if "name" in payload:
            habit.name = validate_string_length(payload["name"], "name", 1, 150)
        if "description" in payload:
            habit.description = payload["description"]
        if "frequency" in payload:
            habit.frequency = validate_choice(payload["frequency"], FREQUENCIES, "frequency")
        if "target_per_period" in payload:
            habit.target_per_period = validate_int(payload["target_per_period"], "target_per_period", 1, 100)
        if "is_active" in payload:
            habit.is_active = bool(payload["is_active"])
        habit.updated_at = datetime.utcnow()
        db.session.commit()
        return success_response(habit.to_dict(), "Habit updated.")
    except ValidationError as e:
        return error_response(str(e), 422)
    except Exception as e:
        db.session.rollback()
        return error_response(f"Failed to update habit: {e}", 500)


@habit_bp.route("/<int:habit_id>", methods=["DELETE"])
def delete_habit(habit_id):
    habit = Habit.query.filter_by(id=habit_id, user_id=get_user_id()).first()
    if not habit:
        return error_response("Habit not found.", 404)
    db.session.delete(habit)
    db.session.commit()
    return success_response(None, "Habit deleted.")


@habit_bp.route("/<int:habit_id>/checkin", methods=["POST"])
def checkin(habit_id):
    """Mark a habit as completed for a given date (defaults to today) and recompute streak."""
    habit = Habit.query.filter_by(id=habit_id, user_id=get_user_id()).first()
    if not habit:
        return error_response("Habit not found.", 404)
    try:
        payload = request.get_json(force=True, silent=True) or {}
        date_str = payload.get("log_date")
        log_date = validate_date_string(date_str) if date_str else datetime.utcnow().date()

        existing = HabitLog.query.filter_by(habit_id=habit.id, log_date=log_date).first()
        if existing:
            existing.completed = True
            existing.notes = payload.get("notes", existing.notes)
        else:
            db.session.add(HabitLog(
                habit_id=habit.id, log_date=log_date, completed=True, notes=payload.get("notes")
            ))
        db.session.commit()

        _recalculate_streak(habit)
        db.session.commit()
        return success_response(habit.to_dict(include_logs=True), "Habit checked in.")
    except ValidationError as e:
        return error_response(str(e), 422)
    except Exception as e:
        db.session.rollback()
        return error_response(f"Failed to check in habit: {e}", 500)


@habit_bp.route("/<int:habit_id>/checkin", methods=["DELETE"])
def undo_checkin(habit_id):
    """Undo a check-in for a given date (defaults to today)."""
    habit = Habit.query.filter_by(id=habit_id, user_id=get_user_id()).first()
    if not habit:
        return error_response("Habit not found.", 404)
    try:
        date_str = request.args.get("log_date")
        log_date = validate_date_string(date_str) if date_str else datetime.utcnow().date()
        log = HabitLog.query.filter_by(habit_id=habit.id, log_date=log_date).first()
        if log:
            db.session.delete(log)
            db.session.commit()
        _recalculate_streak(habit)
        db.session.commit()
        return success_response(habit.to_dict(include_logs=True), "Check-in removed.")
    except ValidationError as e:
        return error_response(str(e), 422)
    except Exception as e:
        db.session.rollback()
        return error_response(f"Failed to undo check-in: {e}", 500)


def _recalculate_streak(habit):
    """Recompute current & longest streak from completed logs (daily habits, consecutive days)."""
    logs = sorted(
        [l.log_date for l in habit.logs if l.completed],
        reverse=True,
    )
    if not logs:
        habit.current_streak = 0
        return

    today = datetime.utcnow().date()
    current_streak = 0
    expected_date = today
    log_set = set(logs)

    # allow the streak to count from today or yesterday (if today not yet logged)
    if today not in log_set:
        expected_date = today - timedelta(days=1)

    while expected_date in log_set:
        current_streak += 1
        expected_date -= timedelta(days=1)

    habit.current_streak = current_streak
    habit.longest_streak = max(habit.longest_streak or 0, current_streak)
