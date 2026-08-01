"""
Calendar Module - REST API
-----------------------------
Endpoints:
  GET    /api/calendar               list events (filters: month, year, start, end, event_type)
  GET    /api/calendar/<id>          get a single event
  POST   /api/calendar               create an event
  PUT    /api/calendar/<id>          update an event
  DELETE /api/calendar/<id>          delete an event
"""

from calendar import monthrange
from datetime import date

from flask import Blueprint, request

from app.extensions import db
from app.models.calendar_event import CalendarEvent, EVENT_TYPES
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

calendar_bp = Blueprint("calendar", __name__)


@calendar_bp.route("", methods=["GET"])
def list_events():
    query = CalendarEvent.query.filter_by(user_id=get_current_user_id())

    month = request.args.get("month", type=int)
    year = request.args.get("year", type=int)
    start = request.args.get("start")
    end = request.args.get("end")
    event_type = request.args.get("event_type")

    try:
        if month and year:
            last_day = monthrange(year, month)[1]
            query = query.filter(
                CalendarEvent.event_date >= date(year, month, 1),
                CalendarEvent.event_date <= date(year, month, last_day),
            )
        elif start and end:
            query = query.filter(
                CalendarEvent.event_date >= parse_date(start, "start"),
                CalendarEvent.event_date <= parse_date(end, "end"),
            )
    except ValidationError as e:
        return error(e.message, 400)
    except ValueError:
        return error("Invalid month/year combination", 400)

    if event_type:
        query = query.filter(CalendarEvent.event_type == event_type)

    events = query.order_by(CalendarEvent.event_date.asc(), CalendarEvent.start_time.asc()).all()
    return success(data=[e.to_dict() for e in events])


@calendar_bp.route("/<int:event_id>", methods=["GET"])
def get_event(event_id):
    event = CalendarEvent.query.filter_by(id=event_id, user_id=get_current_user_id()).first()
    if not event:
        return error("Calendar event not found", 404)
    return success(data=event.to_dict())


@calendar_bp.route("", methods=["POST"])
def create_event():
    payload = request.get_json(silent=True) or {}
    try:
        require_fields(payload, ["title", "event_date"])
        title = validate_string_length(payload.get("title"), "title", max_length=150)
        event_type = validate_choice(payload.get("event_type", "other"), EVENT_TYPES, "event_type")
        event_date = parse_date(payload.get("event_date"), "event_date")
        is_all_day = bool(payload.get("is_all_day", False))
        start_time = None if is_all_day else parse_time(payload.get("start_time"), "start_time")
        end_time = None if is_all_day else parse_time(payload.get("end_time"), "end_time")
        if start_time and end_time and start_time >= end_time:
            raise ValidationError("'end_time' must be after 'start_time'", field="end_time")
    except ValidationError as e:
        return error(e.message, 400)

    event = CalendarEvent(
        user_id=get_current_user_id(),
        title=title,
        description=payload.get("description"),
        event_type=event_type,
        location=payload.get("location"),
        event_date=event_date,
        start_time=start_time,
        end_time=end_time,
        is_all_day=is_all_day,
    )
    db.session.add(event)
    db.session.commit()
    return success(data=event.to_dict(), message="Event created successfully", status_code=201)


@calendar_bp.route("/<int:event_id>", methods=["PUT"])
def update_event(event_id):
    event = CalendarEvent.query.filter_by(id=event_id, user_id=get_current_user_id()).first()
    if not event:
        return error("Calendar event not found", 404)

    payload = request.get_json(silent=True) or {}
    try:
        if "title" in payload:
            event.title = validate_string_length(payload.get("title"), "title", max_length=150)
        if "event_type" in payload:
            event.event_type = validate_choice(payload.get("event_type"), EVENT_TYPES, "event_type")
        if "event_date" in payload:
            event.event_date = parse_date(payload.get("event_date"), "event_date")
        if "is_all_day" in payload:
            event.is_all_day = bool(payload.get("is_all_day"))
        if "start_time" in payload:
            event.start_time = None if event.is_all_day else parse_time(payload.get("start_time"), "start_time")
        if "end_time" in payload:
            event.end_time = None if event.is_all_day else parse_time(payload.get("end_time"), "end_time")
        if event.start_time and event.end_time and event.start_time >= event.end_time:
            raise ValidationError("'end_time' must be after 'start_time'", field="end_time")
        if "description" in payload:
            event.description = payload.get("description")
        if "location" in payload:
            event.location = payload.get("location")
    except ValidationError as e:
        return error(e.message, 400)

    db.session.commit()
    return success(data=event.to_dict(), message="Event updated successfully")


@calendar_bp.route("/<int:event_id>", methods=["DELETE"])
def delete_event(event_id):
    event = CalendarEvent.query.filter_by(id=event_id, user_id=get_current_user_id()).first()
    if not event:
        return error("Calendar event not found", 404)

    db.session.delete(event)
    db.session.commit()
    return success(message="Event deleted successfully")
