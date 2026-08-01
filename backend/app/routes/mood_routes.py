from flask import Blueprint, request
from datetime import datetime

from app.extensions import db
from app.models.mood import MoodEntry
from app.utils.wellness_responses import success_response, error_response
from app.utils.wellness_validators import (
    ValidationError,
    validate_required_fields,
    validate_int,
    validate_date_string,
    validate_choice,
    get_user_id,
)

mood_bp = Blueprint("mood", __name__, url_prefix="/api/mood")

MOODS = {"happy", "sad", "angry", "anxious", "neutral", "excited", "stressed", "calm", "tired"}


@mood_bp.route("", methods=["GET"])
def list_entries():
    try:
        user_id = get_user_id(request.args)
        query = MoodEntry.query.filter_by(user_id=user_id)

        start_date = request.args.get("start_date")
        end_date = request.args.get("end_date")
        if start_date:
            query = query.filter(MoodEntry.entry_date >= validate_date_string(start_date, "start_date"))
        if end_date:
            query = query.filter(MoodEntry.entry_date <= validate_date_string(end_date, "end_date"))

        entries = query.order_by(MoodEntry.entry_date.desc(), MoodEntry.id.desc()).all()
        return success_response([e.to_dict() for e in entries])
    except ValidationError as e:
        return error_response(str(e), 422)
    except Exception as e:
        return error_response(f"Failed to fetch mood entries: {e}", 500)


@mood_bp.route("", methods=["POST"])
def create_entry():
    try:
        payload = request.get_json(force=True, silent=True) or {}
        user_id = get_user_id(payload)
        validate_required_fields(payload, ["mood", "entry_date"])
        mood = validate_choice(payload["mood"], MOODS, "mood")
        intensity = validate_int(payload.get("intensity", 3), "intensity", 1, 5)
        entry_date = validate_date_string(payload["entry_date"])

        entry = MoodEntry(
            user_id=user_id,
            mood=mood,
            intensity=intensity,
            notes=payload.get("notes"),
            triggers=payload.get("triggers"),
            entry_date=entry_date,
        )
        db.session.add(entry)
        db.session.commit()
        return success_response(entry.to_dict(), "Mood entry logged.", 201)
    except ValidationError as e:
        return error_response(str(e), 422)
    except Exception as e:
        db.session.rollback()
        return error_response(f"Failed to log mood entry: {e}", 500)


@mood_bp.route("/<int:entry_id>", methods=["PUT"])
def update_entry(entry_id):
    entry = MoodEntry.query.filter_by(id=entry_id, user_id=get_user_id()).first()
    if not entry:
        return error_response("Mood entry not found.", 404)
    try:
        payload = request.get_json(force=True, silent=True) or {}
        if "mood" in payload:
            entry.mood = validate_choice(payload["mood"], MOODS, "mood")
        if "intensity" in payload:
            entry.intensity = validate_int(payload["intensity"], "intensity", 1, 5)
        if "entry_date" in payload:
            entry.entry_date = validate_date_string(payload["entry_date"])
        if "notes" in payload:
            entry.notes = payload["notes"]
        if "triggers" in payload:
            entry.triggers = payload["triggers"]
        entry.updated_at = datetime.utcnow()
        db.session.commit()
        return success_response(entry.to_dict(), "Mood entry updated.")
    except ValidationError as e:
        return error_response(str(e), 422)
    except Exception as e:
        db.session.rollback()
        return error_response(f"Failed to update mood entry: {e}", 500)


@mood_bp.route("/<int:entry_id>", methods=["DELETE"])
def delete_entry(entry_id):
    entry = MoodEntry.query.filter_by(id=entry_id, user_id=get_user_id()).first()
    if not entry:
        return error_response("Mood entry not found.", 404)
    db.session.delete(entry)
    db.session.commit()
    return success_response(None, "Mood entry deleted.")


@mood_bp.route("/trends", methods=["GET"])
def trends():
    """Simple mood-frequency breakdown over the last N entries (default 30)."""
    try:
        user_id = get_user_id(request.args)
        limit = validate_int(request.args.get("limit", 30), "limit", 1, 365)
        entries = MoodEntry.query.filter_by(user_id=user_id).order_by(
            MoodEntry.entry_date.desc()
        ).limit(limit).all()

        breakdown = {}
        for e in entries:
            breakdown[e.mood] = breakdown.get(e.mood, 0) + 1

        return success_response({
            "entries_considered": len(entries),
            "mood_breakdown": breakdown,
            "average_intensity": round(sum(e.intensity for e in entries) / len(entries), 2) if entries else 0,
        })
    except ValidationError as e:
        return error_response(str(e), 422)
    except Exception as e:
        return error_response(f"Failed to compute mood trends: {e}", 500)
