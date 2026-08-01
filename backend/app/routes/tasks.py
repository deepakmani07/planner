"""
Task Manager Module - REST API
--------------------------------
Endpoints:
  GET    /api/tasks                list tasks (filters: status, priority, category, due_date, goal_id)
  GET    /api/tasks/<id>            get a single task
  POST   /api/tasks                 create a task
  PUT    /api/tasks/<id>            update a task
  DELETE /api/tasks/<id>            delete a task
  PATCH  /api/tasks/<id>/status     update just the status (auto-stamps completed_at)
"""

from datetime import datetime

from flask import Blueprint, request

from app.extensions import db
from app.models.task import Task, TASK_STATUSES, TASK_PRIORITIES
from app.models.goal import Goal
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

tasks_bp = Blueprint("tasks", __name__)


@tasks_bp.route("", methods=["GET"])
def list_tasks():
    query = Task.query.filter_by(user_id=get_current_user_id())

    status = request.args.get("status")
    priority = request.args.get("priority")
    category = request.args.get("category")
    due_date = request.args.get("due_date")
    goal_id = request.args.get("goal_id")

    if status:
        query = query.filter(Task.status == status)
    if priority:
        query = query.filter(Task.priority == priority)
    if category:
        query = query.filter(Task.category == category)
    if due_date:
        try:
            query = query.filter(Task.due_date == parse_date(due_date, "due_date"))
        except ValidationError as e:
            return error(e.message, 400)
    if goal_id:
        query = query.filter(Task.goal_id == goal_id)

    tasks = query.order_by(Task.due_date.asc().nullslast(), Task.priority.desc()).all()
    return success(data=[t.to_dict() for t in tasks])


@tasks_bp.route("/<int:task_id>", methods=["GET"])
def get_task(task_id):
    task = Task.query.filter_by(id=task_id, user_id=get_current_user_id()).first()
    if not task:
        return error("Task not found", 404)
    return success(data=task.to_dict())


@tasks_bp.route("", methods=["POST"])
def create_task():
    payload = request.get_json(silent=True) or {}
    try:
        require_fields(payload, ["title"])
        title = validate_string_length(payload.get("title"), "title", max_length=150)
        priority = validate_choice(payload.get("priority", "medium"), TASK_PRIORITIES, "priority")
        status = validate_choice(payload.get("status", "pending"), TASK_STATUSES, "status")
        due_date = parse_date(payload.get("due_date"), "due_date")
        due_time = parse_time(payload.get("due_time"), "due_time")

        goal_id = payload.get("goal_id")
        if goal_id and not Goal.query.filter_by(id=goal_id, user_id=get_current_user_id()).first():
            raise ValidationError("Linked goal_id does not exist", field="goal_id")
    except ValidationError as e:
        return error(e.message, 400)

    task = Task(
        user_id=get_current_user_id(),
        title=title,
        description=payload.get("description"),
        category=payload.get("category"),
        priority=priority,
        status=status,
        due_date=due_date,
        due_time=due_time,
        goal_id=goal_id,
    )
    db.session.add(task)
    db.session.commit()
    return success(data=task.to_dict(), message="Task created successfully", status_code=201)


@tasks_bp.route("/<int:task_id>", methods=["PUT"])
def update_task(task_id):
    task = Task.query.filter_by(id=task_id, user_id=get_current_user_id()).first()
    if not task:
        return error("Task not found", 404)

    payload = request.get_json(silent=True) or {}
    try:
        if "title" in payload:
            task.title = validate_string_length(payload.get("title"), "title", max_length=150)
        if "priority" in payload:
            task.priority = validate_choice(payload.get("priority"), TASK_PRIORITIES, "priority")
        if "status" in payload:
            task.status = validate_choice(payload.get("status"), TASK_STATUSES, "status")
            task.completed_at = datetime.utcnow() if task.status == "completed" else None
        if "due_date" in payload:
            task.due_date = parse_date(payload.get("due_date"), "due_date")
        if "due_time" in payload:
            task.due_time = parse_time(payload.get("due_time"), "due_time")
        if "description" in payload:
            task.description = payload.get("description")
        if "category" in payload:
            task.category = payload.get("category")
        if "goal_id" in payload:
            goal_id = payload.get("goal_id")
            if goal_id and not Goal.query.filter_by(id=goal_id, user_id=get_current_user_id()).first():
                raise ValidationError("Linked goal_id does not exist", field="goal_id")
            task.goal_id = goal_id
    except ValidationError as e:
        return error(e.message, 400)

    db.session.commit()
    return success(data=task.to_dict(), message="Task updated successfully")


@tasks_bp.route("/<int:task_id>/status", methods=["PATCH"])
def update_status(task_id):
    task = Task.query.filter_by(id=task_id, user_id=get_current_user_id()).first()
    if not task:
        return error("Task not found", 404)

    payload = request.get_json(silent=True) or {}
    try:
        require_fields(payload, ["status"])
        task.status = validate_choice(payload.get("status"), TASK_STATUSES, "status")
    except ValidationError as e:
        return error(e.message, 400)

    task.completed_at = datetime.utcnow() if task.status == "completed" else None
    db.session.commit()
    return success(data=task.to_dict(), message="Task status updated")


@tasks_bp.route("/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
    task = Task.query.filter_by(id=task_id, user_id=get_current_user_id()).first()
    if not task:
        return error("Task not found", 404)

    db.session.delete(task)
    db.session.commit()
    return success(message="Task deleted successfully")
