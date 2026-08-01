"""
Reminder System Module - REST API
------------------------------------
Endpoints:
  GET    /api/reminders                 list reminders (filters: is_active, related_module, upcoming)
  GET    /api/reminders/<id>            get a single reminder
  POST   /api/reminders                 create a reminder
  PUT    /api/reminders/<id>            update a reminder
  DELETE /api/reminders/<id>            delete a reminder
  PATCH  /api/reminders/<id>/dismiss    mark a reminder as sent/inactive
  PATCH  /api/reminders/<id>/snooze     push remind_at forward by N minutes
"""

from datetime import datetime, timedelta

from flask import Blueprint, request

from app.extensions import db
from app.models.reminder import Reminder, REPEAT_OPTIONS, RELATED_MODULES
from app.utils.responses import success, error
from app.utils.productivity_validators import (
    get_current_user_id,
    ValidationError,
    require_fields,
    validate_choice,
    validate_string_length,
    parse_datetime,
    validate_int_range,
)

reminders_bp = Blueprint("reminders", __name__)


@reminders_bp.route("", methods=["GET"])
def list_reminders():
    query = Reminder.query.filter_by(user_id=get_current_user_id())

    is_active = request.args.get("is_active")
    related_module = request.args.get("related_module")
    upcoming_hours = request.args.get("upcoming_hours", type=int)

    if is_active is not None:
        query = query.filter(Reminder.is_active == (is_active.lower() == "true"))
    if related_module:
        query = query.filter(Reminder.related_module == related_module)
    if upcoming_hours is not None:
        now = datetime.utcnow()
        query = query.filter(
            Reminder.remind_at >= now,
            Reminder.remind_at <= now + timedelta(hours=upcoming_hours),
        )

    reminders = query.order_by(Reminder.remind_at.asc()).all()
    return success(data=[r.to_dict() for r in reminders])


@reminders_bp.route("/<int:reminder_id>", methods=["GET"])
def get_reminder(reminder_id):
    reminder = Reminder.query.filter_by(id=reminder_id, user_id=get_current_user_id()).first()
    if not reminder:
        return error("Reminder not found", 404)
    return success(data=reminder.to_dict())


@reminders_bp.route("", methods=["POST"])
def create_reminder():
    payload = request.get_json(silent=True) or {}
    try:
        require_fields(payload, ["title", "remind_at"])
        title = validate_string_length(payload.get("title"), "title", max_length=150)
        remind_at = parse_datetime(payload.get("remind_at"), "remind_at")
        repeat = validate_choice(payload.get("repeat", "none"), REPEAT_OPTIONS, "repeat")
        related_module = validate_choice(
            payload.get("related_module"), RELATED_MODULES, "related_module"
        )
    except ValidationError as e:
        return error(e.message, 400)

    reminder = Reminder(
        user_id=get_current_user_id(),
        title=title,
        message=payload.get("message"),
        remind_at=remind_at,
        repeat=repeat,
        related_module=related_module,
        related_id=payload.get("related_id"),
        is_active=True,
        is_sent=False,
    )
    db.session.add(reminder)
    db.session.commit()
    return success(data=reminder.to_dict(), message="Reminder created successfully", status_code=201)


@reminders_bp.route("/<int:reminder_id>", methods=["PUT"])
def update_reminder(reminder_id):
    reminder = Reminder.query.filter_by(id=reminder_id, user_id=get_current_user_id()).first()
    if not reminder:
        return error("Reminder not found", 404)

    payload = request.get_json(silent=True) or {}
    try:
        if "title" in payload:
            reminder.title = validate_string_length(payload.get("title"), "title", max_length=150)
        if "remind_at" in payload:
            reminder.remind_at = parse_datetime(payload.get("remind_at"), "remind_at")
        if "repeat" in payload:
            reminder.repeat = validate_choice(payload.get("repeat"), REPEAT_OPTIONS, "repeat")
        if "related_module" in payload:
            reminder.related_module = validate_choice(
                payload.get("related_module"), RELATED_MODULES, "related_module"
            )
        if "related_id" in payload:
            reminder.related_id = payload.get("related_id")
        if "message" in payload:
            reminder.message = payload.get("message")
        if "is_active" in payload:
            reminder.is_active = bool(payload.get("is_active"))
    except ValidationError as e:
        return error(e.message, 400)

    db.session.commit()
    return success(data=reminder.to_dict(), message="Reminder updated successfully")


@reminders_bp.route("/<int:reminder_id>/dismiss", methods=["PATCH"])
def dismiss_reminder(reminder_id):
    reminder = Reminder.query.filter_by(id=reminder_id, user_id=get_current_user_id()).first()
    if not reminder:
        return error("Reminder not found", 404)

    reminder.is_sent = True
    if reminder.repeat == "none":
        reminder.is_active = False
    else:
        # roll the reminder forward to its next occurrence
        step = {"daily": timedelta(days=1), "weekly": timedelta(weeks=1), "monthly": timedelta(days=30)}
        reminder.remind_at = reminder.remind_at + step.get(reminder.repeat, timedelta(days=1))
        reminder.is_sent = False

    db.session.commit()
    return success(data=reminder.to_dict(), message="Reminder dismissed")


@reminders_bp.route("/<int:reminder_id>/snooze", methods=["PATCH"])
def snooze_reminder(reminder_id):
    reminder = Reminder.query.filter_by(id=reminder_id, user_id=get_current_user_id()).first()
    if not reminder:
        return error("Reminder not found", 404)

    payload = request.get_json(silent=True) or {}
    try:
        minutes = validate_int_range(payload.get("minutes", 10), "minutes", 1, 1440)
    except ValidationError as e:
        return error(e.message, 400)

    reminder.remind_at = reminder.remind_at + timedelta(minutes=minutes)
    reminder.is_sent = False
    reminder.is_active = True
    db.session.commit()
    return success(data=reminder.to_dict(), message=f"Reminder snoozed by {minutes} minutes")


@reminders_bp.route("/<int:reminder_id>", methods=["DELETE"])
def delete_reminder(reminder_id):
    reminder = Reminder.query.filter_by(id=reminder_id, user_id=get_current_user_id()).first()
    if not reminder:
        return error("Reminder not found", 404)

    db.session.delete(reminder)
    db.session.commit()
    return success(message="Reminder deleted successfully")
