from flask import Blueprint, request
from datetime import datetime

from app.extensions import db
from app.models.health import HealthEntry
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

health_bp = Blueprint("health", __name__, url_prefix="/api/health")

METRIC_TYPES = {"blood_pressure", "heart_rate", "blood_sugar", "temperature", "spo2", "other"}


@health_bp.route("", methods=["GET"])
def list_entries():
    try:
        user_id = get_user_id(request.args)
        query = HealthEntry.query.filter_by(user_id=user_id)

        metric_type = request.args.get("metric_type")
        start_date = request.args.get("start_date")
        end_date = request.args.get("end_date")

        if metric_type:
            query = query.filter(HealthEntry.metric_type == validate_choice(metric_type, METRIC_TYPES, "metric_type"))
        if start_date:
            query = query.filter(HealthEntry.entry_date >= validate_date_string(start_date, "start_date"))
        if end_date:
            query = query.filter(HealthEntry.entry_date <= validate_date_string(end_date, "end_date"))

        entries = query.order_by(HealthEntry.entry_date.desc(), HealthEntry.id.desc()).all()
        return success_response([e.to_dict() for e in entries])
    except ValidationError as e:
        return error_response(str(e), 422)
    except Exception as e:
        return error_response(f"Failed to fetch health entries: {e}", 500)


@health_bp.route("", methods=["POST"])
def create_entry():
    try:
        payload = request.get_json(force=True, silent=True) or {}
        user_id = get_user_id(payload)
        validate_required_fields(payload, ["metric_type", "value", "unit", "entry_date"])
        metric_type = validate_choice(payload["metric_type"], METRIC_TYPES, "metric_type")
        value = validate_positive_number(payload["value"], "value")
        value_secondary = (
            validate_positive_number(payload["value_secondary"], "value_secondary")
            if payload.get("value_secondary") not in (None, "") else None
        )
        unit = validate_string_length(payload["unit"], "unit", 1, 20)
        entry_date = validate_date_string(payload["entry_date"])

        entry = HealthEntry(
            user_id=user_id,
            metric_type=metric_type,
            value=value,
            value_secondary=value_secondary,
            unit=unit,
            notes=payload.get("notes"),
            entry_date=entry_date,
        )
        db.session.add(entry)
        db.session.commit()
        return success_response(entry.to_dict(), "Health entry logged.", 201)
    except ValidationError as e:
        return error_response(str(e), 422)
    except Exception as e:
        db.session.rollback()
        return error_response(f"Failed to log health entry: {e}", 500)


@health_bp.route("/<int:entry_id>", methods=["DELETE"])
def delete_entry(entry_id):
    entry = HealthEntry.query.filter_by(id=entry_id, user_id=get_user_id()).first()
    if not entry:
        return error_response("Health entry not found.", 404)
    db.session.delete(entry)
    db.session.commit()
    return success_response(None, "Health entry deleted.")


@health_bp.route("/latest", methods=["GET"])
def latest_by_metric():
    """Returns the most recent reading for each metric_type (for a dashboard view)."""
    try:
        user_id = get_user_id(request.args)
        result = {}
        for metric in METRIC_TYPES:
            entry = HealthEntry.query.filter_by(user_id=user_id, metric_type=metric).order_by(
                HealthEntry.entry_date.desc(), HealthEntry.id.desc()
            ).first()
            if entry:
                result[metric] = entry.to_dict()
        return success_response(result)
    except Exception as e:
        return error_response(f"Failed to fetch latest health readings: {e}", 500)
