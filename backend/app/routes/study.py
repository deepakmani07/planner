"""
Study Tracker Module - REST API
----------------------------------
Endpoints:
  GET    /api/study                    list study sessions (filters: subject, session_type, start, end)
  GET    /api/study/<id>               get a single session
  POST   /api/study                    log a study session
  PUT    /api/study/<id>               update a session
  DELETE /api/study/<id>               delete a session
  GET    /api/study/stats              aggregated stats (total minutes, by subject, streak)
"""

from datetime import date, timedelta

from flask import Blueprint, request

from app.extensions import db
from app.models.study import StudySession, STUDY_SESSION_TYPES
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

study_bp = Blueprint("study", __name__)


@study_bp.route("", methods=["GET"])
def list_sessions():
    query = StudySession.query.filter_by(user_id=get_current_user_id())

    subject = request.args.get("subject")
    session_type = request.args.get("session_type")
    start = request.args.get("start")
    end = request.args.get("end")

    if subject:
        query = query.filter(StudySession.subject.ilike(f"%{subject}%"))
    if session_type:
        query = query.filter(StudySession.session_type == session_type)
    try:
        if start:
            query = query.filter(StudySession.session_date >= parse_date(start, "start"))
        if end:
            query = query.filter(StudySession.session_date <= parse_date(end, "end"))
    except ValidationError as e:
        return error(e.message, 400)

    sessions = query.order_by(StudySession.session_date.desc()).all()
    return success(data=[s.to_dict() for s in sessions])


@study_bp.route("/stats", methods=["GET"])
def stats():
    days = request.args.get("days", default=30, type=int)
    days = max(1, min(days, 365))
    cutoff = date.today() - timedelta(days=days - 1)

    sessions = StudySession.query.filter(
        StudySession.user_id == get_current_user_id(), StudySession.session_date >= cutoff
    ).all()

    total_minutes = sum(s.duration_minutes or 0 for s in sessions)
    by_subject = {}
    for s in sessions:
        by_subject.setdefault(s.subject, 0)
        by_subject[s.subject] += s.duration_minutes or 0

    ratings = [s.productivity_rating for s in sessions if s.productivity_rating]
    avg_rating = round(sum(ratings) / len(ratings), 2) if ratings else None

    study_dates = {s.session_date for s in sessions}
    streak = 0
    cursor = date.today()
    while cursor in study_dates:
        streak += 1
        cursor -= timedelta(days=1)

    return success(
        data={
            "range_days": days,
            "total_minutes": total_minutes,
            "total_hours": round(total_minutes / 60, 2),
            "session_count": len(sessions),
            "average_productivity_rating": avg_rating,
            "minutes_by_subject": by_subject,
            "current_streak_days": streak,
        }
    )


@study_bp.route("/<int:session_id>", methods=["GET"])
def get_session(session_id):
    session = StudySession.query.filter_by(id=session_id, user_id=get_current_user_id()).first()
    if not session:
        return error("Study session not found", 404)
    return success(data=session.to_dict())


@study_bp.route("", methods=["POST"])
def create_session():
    payload = request.get_json(silent=True) or {}
    try:
        require_fields(payload, ["subject", "session_date"])
        subject = validate_string_length(payload.get("subject"), "subject", max_length=100)
        session_type = validate_choice(
            payload.get("session_type", "reading"), STUDY_SESSION_TYPES, "session_type"
        )
        session_date = parse_date(payload.get("session_date"), "session_date")
        duration_minutes = validate_int_range(
            payload.get("duration_minutes", 0), "duration_minutes", 0, 1440
        )
        productivity_rating = validate_int_range(
            payload.get("productivity_rating"), "productivity_rating", 1, 5
        )
    except ValidationError as e:
        return error(e.message, 400)

    session = StudySession(
        user_id=get_current_user_id(),
        subject=subject,
        topic=payload.get("topic"),
        session_type=session_type,
        session_date=session_date,
        duration_minutes=duration_minutes or 0,
        productivity_rating=productivity_rating,
        notes=payload.get("notes"),
    )
    db.session.add(session)
    db.session.commit()
    return success(data=session.to_dict(), message="Study session logged successfully", status_code=201)


@study_bp.route("/<int:session_id>", methods=["PUT"])
def update_session(session_id):
    session = StudySession.query.filter_by(id=session_id, user_id=get_current_user_id()).first()
    if not session:
        return error("Study session not found", 404)

    payload = request.get_json(silent=True) or {}
    try:
        if "subject" in payload:
            session.subject = validate_string_length(payload.get("subject"), "subject", max_length=100)
        if "session_type" in payload:
            session.session_type = validate_choice(
                payload.get("session_type"), STUDY_SESSION_TYPES, "session_type"
            )
        if "session_date" in payload:
            session.session_date = parse_date(payload.get("session_date"), "session_date")
        if "duration_minutes" in payload:
            session.duration_minutes = validate_int_range(
                payload.get("duration_minutes"), "duration_minutes", 0, 1440
            )
        if "productivity_rating" in payload:
            session.productivity_rating = validate_int_range(
                payload.get("productivity_rating"), "productivity_rating", 1, 5
            )
        if "topic" in payload:
            session.topic = payload.get("topic")
        if "notes" in payload:
            session.notes = payload.get("notes")
    except ValidationError as e:
        return error(e.message, 400)

    db.session.commit()
    return success(data=session.to_dict(), message="Study session updated successfully")


@study_bp.route("/<int:session_id>", methods=["DELETE"])
def delete_session(session_id):
    session = StudySession.query.filter_by(id=session_id, user_id=get_current_user_id()).first()
    if not session:
        return error("Study session not found", 404)

    db.session.delete(session)
    db.session.commit()
    return success(message="Study session deleted successfully")
