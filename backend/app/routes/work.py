"""
Work Tracker Module - REST API
---------------------------------
Endpoints:
  GET    /api/work                   list work logs (filters: status, category, priority, project_name, start, end)
  GET    /api/work/<id>              get a single work log
  POST   /api/work                   create a work log
  PUT    /api/work/<id>              update a work log
  DELETE /api/work/<id>              delete a work log
  PATCH  /api/work/<id>/status       update just the status
  GET    /api/work/stats             aggregated stats (hours by project/category)
"""

from datetime import date, timedelta

from flask import Blueprint, request

from app.extensions import db
from app.models.work import WorkLog, WORK_CATEGORIES, WORK_STATUSES, WORK_PRIORITIES
from app.utils.responses import success, error
from app.utils.productivity_validators import (
    get_current_user_id,
    ValidationError,
    require_fields,
    validate_choice,
    validate_string_length,
    parse_date,
    validate_positive_number,
)

work_bp = Blueprint("work", __name__)


@work_bp.route("", methods=["GET"])
def list_logs():
    query = WorkLog.query.filter_by(user_id=get_current_user_id())

    status = request.args.get("status")
    category = request.args.get("category")
    priority = request.args.get("priority")
    project_name = request.args.get("project_name")
    start = request.args.get("start")
    end = request.args.get("end")

    if status:
        query = query.filter(WorkLog.status == status)
    if category:
        query = query.filter(WorkLog.category == category)
    if priority:
        query = query.filter(WorkLog.priority == priority)
    if project_name:
        query = query.filter(WorkLog.project_name.ilike(f"%{project_name}%"))
    try:
        if start:
            query = query.filter(WorkLog.work_date >= parse_date(start, "start"))
        if end:
            query = query.filter(WorkLog.work_date <= parse_date(end, "end"))
    except ValidationError as e:
        return error(e.message, 400)

    logs = query.order_by(WorkLog.work_date.desc()).all()
    return success(data=[w.to_dict() for w in logs])


@work_bp.route("/stats", methods=["GET"])
def stats():
    days = request.args.get("days", default=7, type=int)
    days = max(1, min(days, 365))
    cutoff = date.today() - timedelta(days=days - 1)

    logs = WorkLog.query.filter(
        WorkLog.user_id == get_current_user_id(), WorkLog.work_date >= cutoff
    ).all()

    total_hours = sum(w.hours_spent or 0 for w in logs)
    by_project = {}
    by_category = {}
    for w in logs:
        by_project[w.project_name] = round(by_project.get(w.project_name, 0) + (w.hours_spent or 0), 2)
        by_category[w.category] = round(by_category.get(w.category, 0) + (w.hours_spent or 0), 2)

    status_counts = {s: 0 for s in WORK_STATUSES}
    for w in logs:
        status_counts[w.status] = status_counts.get(w.status, 0) + 1

    return success(
        data={
            "range_days": days,
            "total_hours": round(total_hours, 2),
            "entry_count": len(logs),
            "hours_by_project": by_project,
            "hours_by_category": by_category,
            "status_counts": status_counts,
        }
    )


@work_bp.route("/<int:log_id>", methods=["GET"])
def get_log(log_id):
    log = WorkLog.query.filter_by(id=log_id, user_id=get_current_user_id()).first()
    if not log:
        return error("Work log not found", 404)
    return success(data=log.to_dict())


@work_bp.route("", methods=["POST"])
def create_log():
    payload = request.get_json(silent=True) or {}
    try:
        require_fields(payload, ["project_name", "work_date"])
        project_name = validate_string_length(payload.get("project_name"), "project_name", max_length=150)
        category = validate_choice(payload.get("category", "other"), WORK_CATEGORIES, "category")
        status = validate_choice(payload.get("status", "pending"), WORK_STATUSES, "status")
        priority = validate_choice(payload.get("priority", "medium"), WORK_PRIORITIES, "priority")
        work_date = parse_date(payload.get("work_date"), "work_date")
        hours_spent = validate_positive_number(payload.get("hours_spent", 0), "hours_spent")
    except ValidationError as e:
        return error(e.message, 400)

    log = WorkLog(
        user_id=get_current_user_id(),
        project_name=project_name,
        task_description=payload.get("task_description"),
        category=category,
        status=status,
        priority=priority,
        work_date=work_date,
        hours_spent=hours_spent or 0,
    )
    db.session.add(log)
    db.session.commit()
    return success(data=log.to_dict(), message="Work log created successfully", status_code=201)


@work_bp.route("/<int:log_id>", methods=["PUT"])
def update_log(log_id):
    log = WorkLog.query.filter_by(id=log_id, user_id=get_current_user_id()).first()
    if not log:
        return error("Work log not found", 404)

    payload = request.get_json(silent=True) or {}
    try:
        if "project_name" in payload:
            log.project_name = validate_string_length(
                payload.get("project_name"), "project_name", max_length=150
            )
        if "category" in payload:
            log.category = validate_choice(payload.get("category"), WORK_CATEGORIES, "category")
        if "status" in payload:
            log.status = validate_choice(payload.get("status"), WORK_STATUSES, "status")
        if "priority" in payload:
            log.priority = validate_choice(payload.get("priority"), WORK_PRIORITIES, "priority")
        if "work_date" in payload:
            log.work_date = parse_date(payload.get("work_date"), "work_date")
        if "hours_spent" in payload:
            log.hours_spent = validate_positive_number(payload.get("hours_spent"), "hours_spent")
        if "task_description" in payload:
            log.task_description = payload.get("task_description")
    except ValidationError as e:
        return error(e.message, 400)

    db.session.commit()
    return success(data=log.to_dict(), message="Work log updated successfully")


@work_bp.route("/<int:log_id>/status", methods=["PATCH"])
def update_status(log_id):
    log = WorkLog.query.filter_by(id=log_id, user_id=get_current_user_id()).first()
    if not log:
        return error("Work log not found", 404)

    payload = request.get_json(silent=True) or {}
    try:
        require_fields(payload, ["status"])
        log.status = validate_choice(payload.get("status"), WORK_STATUSES, "status")
    except ValidationError as e:
        return error(e.message, 400)

    db.session.commit()
    return success(data=log.to_dict(), message="Work log status updated")


@work_bp.route("/<int:log_id>", methods=["DELETE"])
def delete_log(log_id):
    log = WorkLog.query.filter_by(id=log_id, user_id=get_current_user_id()).first()
    if not log:
        return error("Work log not found", 404)

    db.session.delete(log)
    db.session.commit()
    return success(message="Work log deleted successfully")
