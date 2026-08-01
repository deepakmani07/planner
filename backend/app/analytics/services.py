"""
Analytics Module — Service Layer
Owned by: Team Member 4

All aggregation / statistics logic lives here, kept separate from
routes.py so routes stay thin (controller-only). Every function is
read-only against models owned by the Productivity and Wellness
modules (never written to from here).

Post-merge note: this originally targeted a handful of generic
placeholder models (Task/StudySession/WellnessLog/FinanceEntry) written
before the other modules existed. It has been updated to read the real
merged models:

    Productivity:  Task, StudySession, WorkLog
    Wellness:      MoodEntry, SleepEntry, WaterEntry, HealthEntry,
                   Habit, HabitLog, NutritionEntry, SelfCareEntry
    Finance:       ExpenseEntry, IncomeEntry, BudgetPlan

Every query is still wrapped defensively (`_safe_query`): if a table
is empty, unmigrated, or a call raises for any reason, that section
degrades to an empty/zero result instead of crashing the whole
dashboard.
"""

from datetime import datetime, timedelta
from collections import defaultdict

from app.models.task import Task
from app.models.study import StudySession
from app.models.work import WorkLog
from app.models.mood import MoodEntry
from app.models.sleep import SleepEntry
from app.models.water import WaterEntry
from app.models.habit import Habit, HabitLog
from app.models.selfcare import SelfCareEntry
from app.models.expense import ExpenseEntry
from app.models.income import IncomeEntry


def _safe_query(model, user_id, date_field=None, since=None):
    """Return a list of rows for `model` filtered by user (and optionally
    a date lower bound), or [] if anything goes wrong (empty table,
    schema mismatch, etc.) so one module's hiccup can't break the
    whole dashboard."""
    try:
        q = model.query.filter_by(user_id=user_id)
        if since is not None and date_field is not None:
            col = getattr(model, date_field)
            q = q.filter(col >= since)
        return q.all()
    except Exception:
        return []


def get_dashboard_summary(user_id):
    """High-level numbers for the top-of-dashboard summary cards."""
    today = datetime.utcnow().date()
    week_start = today - timedelta(days=today.weekday())

    tasks = _safe_query(Task, user_id)
    tasks_this_week = [
        t for t in tasks
        if getattr(t, "created_at", None) and t.created_at.date() >= week_start
    ]
    completed = [t for t in tasks if getattr(t, "status", "") == "completed"]

    study_sessions = _safe_query(StudySession, user_id, "session_date", week_start)
    study_minutes_week = sum(s.duration_minutes or 0 for s in study_sessions)

    work_logs = _safe_query(WorkLog, user_id, "work_date", week_start)
    work_hours_week = sum(w.hours_spent or 0 for w in work_logs)

    mood_entries = _safe_query(MoodEntry, user_id, "entry_date", week_start)
    avg_mood = (
        round(sum(m.intensity or 0 for m in mood_entries) / len(mood_entries), 1)
        if mood_entries else None
    )

    sleep_entries = _safe_query(SleepEntry, user_id, "sleep_date", week_start)
    avg_sleep_hours = (
        round(sum(s.duration_hours or 0 for s in sleep_entries) / len(sleep_entries), 1)
        if sleep_entries else None
    )

    expense_entries = _safe_query(ExpenseEntry, user_id, "entry_date", week_start)
    income_entries = _safe_query(IncomeEntry, user_id, "entry_date", week_start)
    income = sum(float(e.amount or 0) for e in income_entries)
    expense = sum(float(e.amount or 0) for e in expense_entries)

    habits = _safe_query(Habit, user_id)
    active_habits = [h for h in habits if getattr(h, "is_active", True)]

    return {
        "tasks": {
            "total": len(tasks),
            "completed": len(completed),
            "pending": len(tasks) - len(completed),
            "completion_rate": round((len(completed) / len(tasks)) * 100, 1) if tasks else 0.0,
            "created_this_week": len(tasks_this_week),
        },
        "study": {
            "minutes_this_week": study_minutes_week,
            "hours_this_week": round(study_minutes_week / 60, 1),
        },
        "work": {
            "hours_this_week": round(work_hours_week, 1),
        },
        "wellness": {
            "avg_mood_this_week": avg_mood,
            "avg_sleep_hours_this_week": avg_sleep_hours,
            "mood_logs_this_week": len(mood_entries),
            "active_habits": len(active_habits),
        },
        "finance": {
            "income_this_week": round(income, 2),
            "expense_this_week": round(expense, 2),
            "net_this_week": round(income - expense, 2),
        },
        "generated_at": datetime.utcnow().isoformat() + "Z",
    }


def get_task_completion_trend(user_id, days=14):
    """Daily completed-vs-created counts for a line/bar chart."""
    since = datetime.utcnow().date() - timedelta(days=days - 1)
    tasks = _safe_query(Task, user_id, "created_at", since)

    created_by_day = defaultdict(int)
    completed_by_day = defaultdict(int)

    for t in tasks:
        if t.created_at:
            created_by_day[t.created_at.date().isoformat()] += 1
        if t.completed_at:
            completed_by_day[t.completed_at.date().isoformat()] += 1

    labels = [(since + timedelta(days=i)).isoformat() for i in range(days)]
    return {
        "labels": labels,
        "created": [created_by_day.get(d, 0) for d in labels],
        "completed": [completed_by_day.get(d, 0) for d in labels],
    }


def get_category_breakdown(user_id):
    """Task count grouped by category, for a pie/donut chart."""
    tasks = _safe_query(Task, user_id)
    counts = defaultdict(int)
    for t in tasks:
        category = t.category or "Uncategorized"
        counts[category] += 1
    return {"labels": list(counts.keys()), "values": list(counts.values())}


def get_wellness_trend(user_id, days=14):
    """Combines Mood (intensity 1-5), Sleep (hours), and Self-Care
    'exercise' minutes into one daily trend."""
    since = datetime.utcnow().date() - timedelta(days=days - 1)

    mood_by_day = {}
    for m in _safe_query(MoodEntry, user_id, "entry_date", since):
        if m.entry_date:
            mood_by_day[m.entry_date.isoformat()] = m.intensity

    sleep_by_day = {}
    for s in _safe_query(SleepEntry, user_id, "sleep_date", since):
        if s.sleep_date:
            sleep_by_day[s.sleep_date.isoformat()] = s.duration_hours

    exercise_by_day = defaultdict(int)
    for sc in _safe_query(SelfCareEntry, user_id, "entry_date", since):
        if sc.entry_date and (sc.activity_type or "").lower() == "exercise":
            exercise_by_day[sc.entry_date.isoformat()] += sc.duration_minutes or 0

    labels = [(since + timedelta(days=i)).isoformat() for i in range(days)]
    return {
        "labels": labels,
        "mood": [mood_by_day.get(d) for d in labels],
        "sleep_hours": [sleep_by_day.get(d) for d in labels],
        "exercise_minutes": [exercise_by_day.get(d, 0) for d in labels],
    }


def get_study_time_breakdown(user_id, days=30):
    since = datetime.utcnow().date() - timedelta(days=days - 1)
    sessions = _safe_query(StudySession, user_id, "session_date", since)
    by_subject = defaultdict(int)
    for s in sessions:
        subject = s.subject or "General"
        by_subject[subject] += s.duration_minutes or 0
    return {"labels": list(by_subject.keys()), "minutes": list(by_subject.values())}


def get_finance_overview(user_id, days=30):
    since = datetime.utcnow().date() - timedelta(days=days - 1)
    entries = _safe_query(ExpenseEntry, user_id, "entry_date", since)
    by_category = defaultdict(float)
    for e in entries:
        category = e.category or "Other"
        by_category[category] += float(e.amount or 0)
    return {"labels": list(by_category.keys()), "values": [round(v, 2) for v in by_category.values()]}


def get_habit_consistency(user_id, days=30):
    """Per-habit check-in rate over the period, for a bar chart."""
    since = datetime.utcnow().date() - timedelta(days=days - 1)
    habits = _safe_query(Habit, user_id)
    labels, rates = [], []
    for h in habits:
        try:
            logs_in_range = HabitLog.query.filter(
                HabitLog.habit_id == h.id,
                HabitLog.log_date >= since,
                HabitLog.completed.is_(True),
            ).count()
        except Exception:
            logs_in_range = 0
        labels.append(h.name)
        rates.append(round((logs_in_range / days) * 100, 1))
    return {"labels": labels, "completion_rate_pct": rates}


def generate_report(user_id, period="weekly"):
    """Builds a structured report (used by the Reports view and by
    export endpoints)."""
    days = 7 if period == "weekly" else 30
    summary = get_dashboard_summary(user_id)
    return {
        "period": period,
        "range_days": days,
        "summary": summary,
        "task_trend": get_task_completion_trend(user_id, days=days),
        "category_breakdown": get_category_breakdown(user_id),
        "wellness_trend": get_wellness_trend(user_id, days=days),
        "study_breakdown": get_study_time_breakdown(user_id, days=days),
        "finance_overview": get_finance_overview(user_id, days=days),
        "habit_consistency": get_habit_consistency(user_id, days=days),
        "generated_at": datetime.utcnow().isoformat() + "Z",
    }


def generate_ai_insights(user_id):
    """Rule-based statistical insights (fast, deterministic, no external
    AI call — no dedicated AI module was included in this project to
    integrate with, so this surfaces patterns from the user's own data
    instead).
    """
    insights = []
    summary = get_dashboard_summary(user_id)

    completion_rate = summary["tasks"]["completion_rate"]
    if summary["tasks"]["total"] == 0:
        insights.append({
            "type": "info",
            "title": "No tasks yet",
            "message": "Add a few tasks in Planner to start seeing productivity insights here.",
        })
    elif completion_rate >= 80:
        insights.append({
            "type": "positive",
            "title": "Strong completion rate",
            "message": f"You're completing {completion_rate}% of your tasks this period — keep it up.",
        })
    elif completion_rate < 40:
        insights.append({
            "type": "warning",
            "title": "Low completion rate",
            "message": f"Only {completion_rate}% of tasks are completed. Consider breaking tasks into smaller steps.",
        })

    trend = get_task_completion_trend(user_id, days=14)
    last7 = sum(trend["completed"][-7:])
    prev7 = sum(trend["completed"][:7])
    if prev7 > 0:
        change = round(((last7 - prev7) / prev7) * 100, 1)
        if change >= 20:
            insights.append({
                "type": "positive",
                "title": "Productivity trending up",
                "message": f"Task completions rose {change}% vs. the previous week.",
            })
        elif change <= -20:
            insights.append({
                "type": "warning",
                "title": "Productivity dipped",
                "message": f"Task completions fell {abs(change)}% vs. the previous week.",
            })

    avg_mood = summary["wellness"]["avg_mood_this_week"]
    if avg_mood is not None and avg_mood < 3:
        insights.append({
            "type": "warning",
            "title": "Mood trending low",
            "message": "Your logged mood has been on the lower side this week. Consider a short wellness break.",
        })

    avg_sleep = summary["wellness"]["avg_sleep_hours_this_week"]
    if avg_sleep is not None and avg_sleep < 6:
        insights.append({
            "type": "warning",
            "title": "Low sleep this week",
            "message": f"You're averaging {avg_sleep}h of sleep — under the commonly recommended 7-9h range.",
        })

    net = summary["finance"]["net_this_week"]
    if net < 0:
        insights.append({
            "type": "warning",
            "title": "Spending exceeded income",
            "message": f"Expenses outpaced income by {abs(net)} this week.",
        })

    if not insights:
        insights.append({
            "type": "info",
            "title": "All steady",
            "message": "No significant changes detected this period. Keep going!",
        })

    return insights
