from flask import Blueprint, request
from datetime import datetime, timedelta

from app.extensions import db
from app.models.sleep import SleepEntry
from app.utils.wellness_responses import success_response, error_response
from app.utils.wellness_validators import (
    ValidationError,
    validate_required_fields,
    validate_date_string,
    validate_choice,
    get_user_id,
)

sleep_bp = Blueprint("sleep", __name__, url_prefix="/api/sleep")

QUALITY_LEVELS = {"poor", "average", "good", "excellent"}


def _parse_time(value, field_name):
    try:
        return datetime.strptime(value, "%H:%M").time()
    except (TypeError, ValueError):
        raise ValidationError(f"'{field_name}' must be in HH:MM 24-hour format.")


def _compute_duration(sleep_time, wake_time):
    base = datetime(2000, 1, 1)
    start = datetime.combine(base, sleep_time)
    end = datetime.combine(base, wake_time)
    if end <= start:
        end += timedelta(days=1)
    return round((end - start).total_seconds() / 3600, 2)


@sleep_bp.route("", methods=["GET"])
def list_entries():
    try:
        user_id = get_user_id(request.args)
        query = SleepEntry.query.filter_by(user_id=user_id)

        start_date = request.args.get("start_date")
        end_date = request.args.get("end_date")
        if start_date:
            query = query.filter(SleepEntry.sleep_date >= validate_date_string(start_date, "start_date"))
        if end_date:
            query = query.filter(SleepEntry.sleep_date <= validate_date_string(end_date, "end_date"))

        entries = query.order_by(SleepEntry.sleep_date.desc()).all()
        return success_response([e.to_dict() for e in entries])
    except ValidationError as e:
        return error_response(str(e), 422)
    except Exception as e:
        return error_response(f"Failed to fetch sleep entries: {e}", 500)


@sleep_bp.route("", methods=["POST"])
def create_entry():
    try:
        payload = request.get_json(force=True, silent=True) or {}
        user_id = get_user_id(payload)
        validate_required_fields(payload, ["sleep_date", "sleep_time", "wake_time"])

        sleep_date = validate_date_string(payload["sleep_date"], "sleep_date")
        sleep_time = _parse_time(payload["sleep_time"], "sleep_time")
        wake_time = _parse_time(payload["wake_time"], "wake_time")
        quality = validate_choice(payload.get("quality", "average"), QUALITY_LEVELS, "quality")
        duration_hours = _compute_duration(sleep_time, wake_time)

        entry = SleepEntry(
            user_id=user_id,
            sleep_date=sleep_date,
            sleep_time=sleep_time,
            wake_time=wake_time,
            duration_hours=duration_hours,
            quality=quality,
            notes=payload.get("notes"),
        )
        db.session.add(entry)
        db.session.commit()
        return success_response(entry.to_dict(), "Sleep entry logged.", 201)
    except ValidationError as e:
        return error_response(str(e), 422)
    except Exception as e:
        db.session.rollback()
        return error_response(f"Failed to log sleep entry: {e}", 500)


@sleep_bp.route("/<int:entry_id>", methods=["PUT"])
def update_entry(entry_id):
    entry = SleepEntry.query.filter_by(id=entry_id, user_id=get_user_id()).first()
    if not entry:
        return error_response("Sleep entry not found.", 404)
    try:
        payload = request.get_json(force=True, silent=True) or {}
        if "sleep_date" in payload:
            entry.sleep_date = validate_date_string(payload["sleep_date"], "sleep_date")
        if "sleep_time" in payload:
            entry.sleep_time = _parse_time(payload["sleep_time"], "sleep_time")
        if "wake_time" in payload:
            entry.wake_time = _parse_time(payload["wake_time"], "wake_time")
        if "quality" in payload:
            entry.quality = validate_choice(payload["quality"], QUALITY_LEVELS, "quality")
        if "notes" in payload:
            entry.notes = payload["notes"]
        entry.duration_hours = _compute_duration(entry.sleep_time, entry.wake_time)
        entry.updated_at = datetime.utcnow()
        db.session.commit()
        return success_response(entry.to_dict(), "Sleep entry updated.")
    except ValidationError as e:
        return error_response(str(e), 422)
    except Exception as e:
        db.session.rollback()
        return error_response(f"Failed to update sleep entry: {e}", 500)


@sleep_bp.route("/<int:entry_id>", methods=["DELETE"])
def delete_entry(entry_id):
    entry = SleepEntry.query.filter_by(id=entry_id, user_id=get_user_id()).first()
    if not entry:
        return error_response("Sleep entry not found.", 404)
    db.session.delete(entry)
    db.session.commit()
    return success_response(None, "Sleep entry deleted.")


@sleep_bp.route("/summary", methods=["GET"])
def summary():
    try:
        user_id = get_user_id(request.args)
        entries = SleepEntry.query.filter_by(user_id=user_id).order_by(
            SleepEntry.sleep_date.desc()
        ).limit(7).all()
        if not entries:
            return success_response({"average_duration_hours": 0, "average_quality_score": 0, "entries_considered": 0})

        quality_map = {"poor": 1, "average": 2, "good": 3, "excellent": 4}
        avg_duration = round(sum(e.duration_hours for e in entries) / len(entries), 2)
        avg_quality = round(sum(quality_map.get(e.quality, 2) for e in entries) / len(entries), 2)
        return success_response({
            "average_duration_hours": avg_duration,
            "average_quality_score": avg_quality,
            "entries_considered": len(entries),
        })
    except Exception as e:
        return error_response(f"Failed to compute sleep summary: {e}", 500)
