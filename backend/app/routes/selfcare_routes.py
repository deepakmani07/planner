from flask import Blueprint, request

from app.extensions import db
from app.models.selfcare import SelfCareEntry
from app.utils.wellness_responses import success_response, error_response
from app.utils.wellness_validators import (
    ValidationError,
    validate_required_fields,
    validate_int,
    validate_date_string,
    validate_choice,
    get_user_id,
)

selfcare_bp = Blueprint("selfcare", __name__, url_prefix="/api/self-care")

ACTIVITY_TYPES = {"meditation", "exercise", "reading", "journaling", "therapy", "hobby", "rest", "other"}


@selfcare_bp.route("", methods=["GET"])
def list_entries():
    try:
        user_id = get_user_id(request.args)
        query = SelfCareEntry.query.filter_by(user_id=user_id)

        activity_type = request.args.get("activity_type")
        start_date = request.args.get("start_date")
        end_date = request.args.get("end_date")

        if activity_type:
            query = query.filter(SelfCareEntry.activity_type == validate_choice(activity_type, ACTIVITY_TYPES, "activity_type"))
        if start_date:
            query = query.filter(SelfCareEntry.entry_date >= validate_date_string(start_date, "start_date"))
        if end_date:
            query = query.filter(SelfCareEntry.entry_date <= validate_date_string(end_date, "end_date"))

        entries = query.order_by(SelfCareEntry.entry_date.desc(), SelfCareEntry.id.desc()).all()
        return success_response([e.to_dict() for e in entries])
    except ValidationError as e:
        return error_response(str(e), 422)
    except Exception as e:
        return error_response(f"Failed to fetch self-care entries: {e}", 500)


@selfcare_bp.route("", methods=["POST"])
def create_entry():
    try:
        payload = request.get_json(force=True, silent=True) or {}
        user_id = get_user_id(payload)
        validate_required_fields(payload, ["activity_type", "duration_minutes", "entry_date"])
        activity_type = validate_choice(payload["activity_type"], ACTIVITY_TYPES, "activity_type")
        duration_minutes = validate_int(payload["duration_minutes"], "duration_minutes", 0, 1440)
        entry_date = validate_date_string(payload["entry_date"])

        entry = SelfCareEntry(
            user_id=user_id,
            activity_type=activity_type,
            duration_minutes=duration_minutes,
            mood_after=payload.get("mood_after"),
            notes=payload.get("notes"),
            entry_date=entry_date,
        )
        db.session.add(entry)
        db.session.commit()
        return success_response(entry.to_dict(), "Self-care entry logged.", 201)
    except ValidationError as e:
        return error_response(str(e), 422)
    except Exception as e:
        db.session.rollback()
        return error_response(f"Failed to log self-care entry: {e}", 500)


@selfcare_bp.route("/<int:entry_id>", methods=["DELETE"])
def delete_entry(entry_id):
    entry = SelfCareEntry.query.filter_by(id=entry_id, user_id=get_user_id()).first()
    if not entry:
        return error_response("Self-care entry not found.", 404)
    db.session.delete(entry)
    db.session.commit()
    return success_response(None, "Self-care entry deleted.")


@selfcare_bp.route("/summary", methods=["GET"])
def summary():
    try:
        user_id = get_user_id(request.args)
        limit = validate_int(request.args.get("limit", 30), "limit", 1, 365)
        entries = SelfCareEntry.query.filter_by(user_id=user_id).order_by(
            SelfCareEntry.entry_date.desc()
        ).limit(limit).all()

        by_activity = {}
        for e in entries:
            by_activity[e.activity_type] = by_activity.get(e.activity_type, 0) + e.duration_minutes

        return success_response({
            "total_minutes": sum(by_activity.values()),
            "by_activity_minutes": by_activity,
            "entries_considered": len(entries),
        })
    except ValidationError as e:
        return error_response(str(e), 422)
    except Exception as e:
        return error_response(f"Failed to compute self-care summary: {e}", 500)
