"""
Importing every model here ensures they are all registered on the
shared SQLAlchemy metadata before db.create_all() runs in the
application factory (app/__init__.py). Order matters only in that
`User` (Auth) is imported first since every other module's `user_id`
is a foreign key into `users.id`.
"""

# --- Auth module (Team Member 1) -----------------------------------------
from app.models.user import User
from app.models.user_preferences import UserPreferences
from app.models.token_blocklist import TokenBlocklist

# --- Productivity module (Team Member 2) ----------------------------------
from app.models.goal import Goal
from app.models.task import Task
from app.models.planner import PlannerEntry
from app.models.calendar_event import CalendarEvent
from app.models.reminder import Reminder
from app.models.study import StudySession
from app.models.work import WorkLog

# --- Wellness + Finance module (Team Member 3) -----------------------------
from app.models.nutrition import NutritionEntry
from app.models.water import WaterEntry, WaterGoal
from app.models.habit import Habit, HabitLog
from app.models.sleep import SleepEntry
from app.models.mood import MoodEntry
from app.models.weight import WeightEntry, WeightGoal
from app.models.health import HealthEntry
from app.models.expense import ExpenseEntry
from app.models.budget import BudgetPlan
from app.models.income import IncomeEntry
from app.models.selfcare import SelfCareEntry
from app.models.vault import VaultDocument

__all__ = [
    # Auth
    "User", "UserPreferences", "TokenBlocklist",
    # Productivity
    "Goal", "Task", "PlannerEntry", "CalendarEvent", "Reminder", "StudySession", "WorkLog",
    # Wellness + Finance
    "NutritionEntry", "WaterEntry", "WaterGoal", "Habit", "HabitLog", "SleepEntry",
    "MoodEntry", "WeightEntry", "WeightGoal", "HealthEntry", "ExpenseEntry",
    "BudgetPlan", "IncomeEntry", "SelfCareEntry", "VaultDocument",
]
