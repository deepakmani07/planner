"""
Planner Module - REST API (daily/weekly time-blocking)
---------------------------------------------------------
Endpoints:
  GET    /api/planner                    list entries (filters: date, start, end, category)
  GET    /api/planner/<id>               get a single entry
  POST   /api/planner                    create an entry
  PUT    /api/planner/<id>               update an entry
  DELETE /api/planner/<id>               delete an entry
  PATCH  /api/planner/<id>/complete      toggle completion
"""

from flask import Blueprint, request

from app.extensions import db
from app.models.planner import PlannerEntry, PLANNER_CATEGORIES
from app.utils.responses import success, error
from app.utils.productivity_validators import (
    get_current_user_id,
    ValidationError,
    require_fields,
    validate_choice,
    validate_string_length,
    parse_date,
    parse_time,
)

planner_bp = Blueprint("planner", __name__)


def _validate_time_window(start_time, end_time):
    if start_time and end_time and start_time >= end_time:
        raise ValidationError("'end_time' must be after 'start_time'", field="end_time")


@planner_bp.route("", methods=["GET"])
def list_entries():
    query = PlannerEntry.query.filter_by(user_id=get_current_user_id())

    plan_date = request.args.get("date")
    start = request.args.get("start")
    end = request.args.get("end")
    category = request.args.get("category")

    try:
        if plan_date:
            query = query.filter(PlannerEntry.plan_date == parse_date(plan_date, "date"))
        if start:
            query = query.filter(PlannerEntry.plan_date >= parse_date(start, "start"))
        if end:
            query = query.filter(PlannerEntry.plan_date <= parse_date(end, "end"))
    except ValidationError as e:
        return error(e.message, 400)

    if category:
        query = query.filter(PlannerEntry.category == category)

    entries = query.order_by(PlannerEntry.plan_date.asc(), PlannerEntry.start_time.asc()).all()
    return success(data=[e.to_dict() for e in entries])


@planner_bp.route("/<int:entry_id>", methods=["GET"])
def get_entry(entry_id):
    entry = PlannerEntry.query.filter_by(id=entry_id, user_id=get_current_user_id()).first()
    if not entry:
        return error("Planner entry not found", 404)
    return success(data=entry.to_dict())


@planner_bp.route("", methods=["POST"])
def create_entry():
    payload = request.get_json(silent=True) or {}
    try:
        require_fields(payload, ["title", "plan_date", "start_time", "end_time"])
        title = validate_string_length(payload.get("title"), "title", max_length=150)
        category = validate_choice(payload.get("category", "other"), PLANNER_CATEGORIES, "category")
        plan_date = parse_date(payload.get("plan_date"), "plan_date")
        start_time = parse_time(payload.get("start_time"), "start_time")
        end_time = parse_time(payload.get("end_time"), "end_time")
        _validate_time_window(start_time, end_time)
    except ValidationError as e:
        return error(e.message, 400)

    entry = PlannerEntry(
        user_id=get_current_user_id(),
        title=title,
        notes=payload.get("notes"),
        category=category,
        plan_date=plan_date,
        start_time=start_time,
        end_time=end_time,
    )
    db.session.add(entry)
    db.session.commit()
    return success(data=entry.to_dict(), message="Planner entry created successfully", status_code=201)


@planner_bp.route("/<int:entry_id>", methods=["PUT"])
def update_entry(entry_id):
    entry = PlannerEntry.query.filter_by(id=entry_id, user_id=get_current_user_id()).first()
    if not entry:
        return error("Planner entry not found", 404)

    payload = request.get_json(silent=True) or {}
    try:
        if "title" in payload:
            entry.title = validate_string_length(payload.get("title"), "title", max_length=150)
        if "category" in payload:
            entry.category = validate_choice(payload.get("category"), PLANNER_CATEGORIES, "category")
        if "plan_date" in payload:
            entry.plan_date = parse_date(payload.get("plan_date"), "plan_date")
        if "start_time" in payload:
            entry.start_time = parse_time(payload.get("start_time"), "start_time")
        if "end_time" in payload:
            entry.end_time = parse_time(payload.get("end_time"), "end_time")
        _validate_time_window(entry.start_time, entry.end_time)
        if "notes" in payload:
            entry.notes = payload.get("notes")
    except ValidationError as e:
        return error(e.message, 400)

    db.session.commit()
    return success(data=entry.to_dict(), message="Planner entry updated successfully")


@planner_bp.route("/<int:entry_id>/complete", methods=["PATCH"])
def toggle_complete(entry_id):
    entry = PlannerEntry.query.filter_by(id=entry_id, user_id=get_current_user_id()).first()
    if not entry:
        return error("Planner entry not found", 404)

    payload = request.get_json(silent=True) or {}
    entry.is_completed = bool(payload.get("is_completed", not entry.is_completed))
    db.session.commit()
    return success(data=entry.to_dict(), message="Planner entry updated")


@planner_bp.route("/<int:entry_id>", methods=["DELETE"])
def delete_entry(entry_id):
    entry = PlannerEntry.query.filter_by(id=entry_id, user_id=get_current_user_id()).first()
    if not entry:
        return error("Planner entry not found", 404)

    db.session.delete(entry)
    db.session.commit()
    return success(message="Planner entry deleted successfully")
