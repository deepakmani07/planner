"""
Goals Module - REST API
------------------------
Endpoints:
  GET    /api/goals              list goals (filters: status, category, priority)
  GET    /api/goals/<id>         get a single goal
  POST   /api/goals              create a goal
  PUT    /api/goals/<id>         update a goal
  DELETE /api/goals/<id>         delete a goal
  PATCH  /api/goals/<id>/progress   update just the progress percentage
"""

from flask import Blueprint, request

from app.extensions import db
from app.models.goal import Goal, GOAL_STATUSES, GOAL_PRIORITIES
from app.utils.responses import success, error
from app.utils.productivity_validators import (
    get_current_user_id,
    ValidationError,
    require_fields,
    validate_choice,
    validate_string_length,
    parse_date,
    validate_int_range,
)

goals_bp = Blueprint("goals", __name__)


@goals_bp.route("", methods=["GET"])
def list_goals():
    query = Goal.query.filter_by(user_id=get_current_user_id())

    status = request.args.get("status")
    category = request.args.get("category")
    priority = request.args.get("priority")

    if status:
        query = query.filter(Goal.status == status)
    if category:
        query = query.filter(Goal.category == category)
    if priority:
        query = query.filter(Goal.priority == priority)

    goals = query.order_by(Goal.created_at.desc()).all()
    return success(data=[g.to_dict() for g in goals])


@goals_bp.route("/<int:goal_id>", methods=["GET"])
def get_goal(goal_id):
    goal = Goal.query.filter_by(id=goal_id, user_id=get_current_user_id()).first()
    if not goal:
        return error("Goal not found", 404)
    return success(data=goal.to_dict())


@goals_bp.route("", methods=["POST"])
def create_goal():
    payload = request.get_json(silent=True) or {}
    try:
        require_fields(payload, ["title"])
        title = validate_string_length(payload.get("title"), "title", max_length=150)
        priority = validate_choice(payload.get("priority", "medium"), GOAL_PRIORITIES, "priority")
        status = validate_choice(payload.get("status", "not_started"), GOAL_STATUSES, "status")
        target_date = parse_date(payload.get("target_date"), "target_date")
        progress = validate_int_range(payload.get("progress", 0), "progress", 0, 100)
    except ValidationError as e:
        return error(e.message, 400)

    goal = Goal(
        user_id=get_current_user_id(),
        title=title,
        description=payload.get("description"),
        category=payload.get("category"),
        priority=priority,
        status=status,
        progress=progress or 0,
        target_date=target_date,
    )
    db.session.add(goal)
    db.session.commit()
    return success(data=goal.to_dict(), message="Goal created successfully", status_code=201)


@goals_bp.route("/<int:goal_id>", methods=["PUT"])
def update_goal(goal_id):
    goal = Goal.query.filter_by(id=goal_id, user_id=get_current_user_id()).first()
    if not goal:
        return error("Goal not found", 404)

    payload = request.get_json(silent=True) or {}
    try:
        if "title" in payload:
            goal.title = validate_string_length(payload.get("title"), "title", max_length=150)
        if "priority" in payload:
            goal.priority = validate_choice(payload.get("priority"), GOAL_PRIORITIES, "priority")
        if "status" in payload:
            goal.status = validate_choice(payload.get("status"), GOAL_STATUSES, "status")
        if "progress" in payload:
            goal.progress = validate_int_range(payload.get("progress"), "progress", 0, 100)
        if "target_date" in payload:
            goal.target_date = parse_date(payload.get("target_date"), "target_date")
        if "description" in payload:
            goal.description = payload.get("description")
        if "category" in payload:
            goal.category = payload.get("category")
    except ValidationError as e:
        return error(e.message, 400)

    db.session.commit()
    return success(data=goal.to_dict(), message="Goal updated successfully")


@goals_bp.route("/<int:goal_id>/progress", methods=["PATCH"])
def update_progress(goal_id):
    goal = Goal.query.filter_by(id=goal_id, user_id=get_current_user_id()).first()
    if not goal:
        return error("Goal not found", 404)

    payload = request.get_json(silent=True) or {}
    try:
        require_fields(payload, ["progress"])
        goal.progress = validate_int_range(payload.get("progress"), "progress", 0, 100)
    except ValidationError as e:
        return error(e.message, 400)

    if goal.progress == 100:
        goal.status = "completed"
    elif goal.progress > 0 and goal.status == "not_started":
        goal.status = "in_progress"

    db.session.commit()
    return success(data=goal.to_dict(), message="Progress updated")


@goals_bp.route("/<int:goal_id>", methods=["DELETE"])
def delete_goal(goal_id):
    goal = Goal.query.filter_by(id=goal_id, user_id=get_current_user_id()).first()
    if not goal:
        return error("Goal not found", 404)

    db.session.delete(goal)
    db.session.commit()
    return success(message="Goal deleted successfully")
