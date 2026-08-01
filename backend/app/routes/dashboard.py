"""
Dashboard Module - REST API
----------------------------
Read-only aggregation endpoints that summarise data owned by the other
productivity modules (Goals, Tasks, Planner, Calendar, Reminders, Study,
Work), scoped to the authenticated user. No new tables are introduced
here - this blueprint only queries existing models.

Endpoints:
  GET /api/dashboard/summary    high-level counts + today's snapshot
  GET /api/dashboard/today      everything scheduled for "today" in one call
  GET /api/dashboard/upcoming   upcoming items across modules (next N days)
"""

from datetime import date, timedelta

from flask import Blueprint, request

from app.models.goal import Goal
from app.models.task import Task
from app.models.planner import PlannerEntry
from app.models.calendar_event import CalendarEvent
from app.models.reminder import Reminder
from app.models.study import StudySession
from app.models.work import WorkLog
from app.utils.responses import success
from app.utils.productivity_validators import get_current_user_id

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/summary", methods=["GET"])
def summary():
    uid = get_current_user_id()
    today = date.today()

    goals_total = Goal.query.filter_by(user_id=uid).count()
    goals_completed = Goal.query.filter_by(user_id=uid, status="completed").count()
    goals_in_progress = Goal.query.filter_by(user_id=uid, status="in_progress").count()

    tasks_total = Task.query.filter_by(user_id=uid).count()
    tasks_pending = Task.query.filter_by(user_id=uid, status="pending").count()
    tasks_completed = Task.query.filter_by(user_id=uid, status="completed").count()
    tasks_overdue = Task.query.filter(
        Task.user_id == uid, Task.due_date < today, Task.status.notin_(["completed", "cancelled"])
    ).count()
    tasks_due_today = Task.query.filter(
        Task.user_id == uid, Task.due_date == today, Task.status.notin_(["completed", "cancelled"])
    ).count()

    planner_today_total = PlannerEntry.query.filter_by(user_id=uid, plan_date=today).count()
    planner_today_done = PlannerEntry.query.filter_by(
        user_id=uid, plan_date=today, is_completed=True
    ).count()

    events_today = CalendarEvent.query.filter_by(user_id=uid, event_date=today).count()

    reminders_active = Reminder.query.filter_by(user_id=uid, is_active=True).count()
    reminders_due_soon = Reminder.query.filter(
        Reminder.user_id == uid,
        Reminder.is_active.is_(True),
        Reminder.remind_at >= date.today(),
        Reminder.remind_at <= date.today() + timedelta(days=1),
    ).count()

    study_minutes_week = _sum_last_n_days(StudySession, "duration_minutes", "session_date", 7, uid)
    work_hours_week = _sum_last_n_days(WorkLog, "hours_spent", "work_date", 7, uid)

    return success(
        data={
            "goals": {
                "total": goals_total,
                "completed": goals_completed,
                "in_progress": goals_in_progress,
                "completion_rate": _pct(goals_completed, goals_total),
            },
            "tasks": {
                "total": tasks_total,
                "pending": tasks_pending,
                "completed": tasks_completed,
                "overdue": tasks_overdue,
                "due_today": tasks_due_today,
                "completion_rate": _pct(tasks_completed, tasks_total),
            },
            "planner": {
                "today_total": planner_today_total,
                "today_completed": planner_today_done,
            },
            "calendar": {"events_today": events_today},
            "reminders": {"active": reminders_active, "due_soon": reminders_due_soon},
            "study": {"minutes_last_7_days": study_minutes_week},
            "work": {"hours_last_7_days": round(work_hours_week, 2)},
        }
    )


@dashboard_bp.route("/today", methods=["GET"])
def today_snapshot():
    uid = get_current_user_id()
    today = date.today()

    tasks = (
        Task.query.filter_by(user_id=uid, due_date=today)
        .order_by(Task.priority.desc())
        .all()
    )
    planner_entries = (
        PlannerEntry.query.filter_by(user_id=uid, plan_date=today)
        .order_by(PlannerEntry.start_time.asc())
        .all()
    )
    events = (
        CalendarEvent.query.filter_by(user_id=uid, event_date=today)
        .order_by(CalendarEvent.start_time.asc())
        .all()
    )
    active_reminders = Reminder.query.filter_by(user_id=uid, is_active=True).all()
    reminders_today = [r for r in active_reminders if r.remind_at and r.remind_at.date() == today]

    return success(
        data={
            "date": today.isoformat(),
            "tasks": [t.to_dict() for t in tasks],
            "planner_entries": [p.to_dict() for p in planner_entries],
            "events": [e.to_dict() for e in events],
            "reminders": [r.to_dict() for r in reminders_today],
        }
    )


@dashboard_bp.route("/upcoming", methods=["GET"])
def upcoming():
    uid = get_current_user_id()
    days = request.args.get("days", default=7, type=int)
    days = max(1, min(days, 30))
    today = date.today()
    end_date = today + timedelta(days=days)

    tasks = (
        Task.query.filter(
            Task.user_id == uid,
            Task.due_date >= today,
            Task.due_date <= end_date,
            Task.status.notin_(["completed", "cancelled"]),
        )
        .order_by(Task.due_date.asc())
        .all()
    )
    events = (
        CalendarEvent.query.filter(
            CalendarEvent.user_id == uid,
            CalendarEvent.event_date >= today,
            CalendarEvent.event_date <= end_date,
        )
        .order_by(CalendarEvent.event_date.asc())
        .all()
    )
    goals_due = (
        Goal.query.filter(
            Goal.user_id == uid,
            Goal.target_date >= today,
            Goal.target_date <= end_date,
            Goal.status.notin_(["completed", "abandoned"]),
        )
        .order_by(Goal.target_date.asc())
        .all()
    )

    return success(
        data={
            "range_days": days,
            "tasks": [t.to_dict() for t in tasks],
            "events": [e.to_dict() for e in events],
            "goals": [g.to_dict() for g in goals_due],
        }
    )


def _pct(part, whole):
    if not whole:
        return 0
    return round((part / whole) * 100, 1)


def _sum_last_n_days(model, value_field, date_field, n, user_id):
    cutoff = date.today() - timedelta(days=n - 1)
    rows = model.query.filter(
        model.user_id == user_id, getattr(model, date_field) >= cutoff
    ).all()
    return sum(getattr(row, value_field) or 0 for row in rows)
