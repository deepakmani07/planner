"""
Application factory for the merged RoutineX backend.

create_app() wires together configuration, extensions (db, jwt,
bcrypt, cors), every team member's blueprints, JWT-based route
protection, and global error handlers.

Module ownership (unchanged business logic, only import paths and
user-scoping were touched during integration — see each module's
route/model files for details):

  Team Member 1 - Auth, Profile, Preferences   (app/routes/auth.py, profile.py, preferences.py)
  Team Member 2 - Productivity                 (app/routes/goals.py, tasks.py, planner.py,
                                                  calendar.py, reminders.py, study.py, work.py,
                                                  dashboard.py)
  Team Member 3 - Wellness + Finance            (app/routes/*_routes.py - nutrition, water,
                                                  habit, sleep, mood, weight, health, expense,
                                                  budget, income, selfcare, vault)
  Team Member 4 - Analytics + AI + Settings      (app/analytics/*; Settings reuses the Auth
                                                  module's existing Profile/Preferences API)
"""

import logging
import os

from flask import Flask

from app.config import get_config
from app.extensions import db, jwt, bcrypt, cors
from app.utils.error_handlers import register_error_handlers
from app.utils.responses import error_response


def create_app(config_object=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_object or get_config())

    os.makedirs(app.instance_path, exist_ok=True)

    logging.basicConfig(level=logging.INFO)

    _init_extensions(app)
    _register_jwt_callbacks(app)
    _register_blueprints(app)
    register_error_handlers(app)

    # NOTE: this is intentionally "/api/health-check", not "/api/health" —
    # the Wellness module's health *vitals tracker* blueprint already
    # owns "/api/health" (GET/POST for blood pressure, heart rate, etc.),
    # so the infra health-check uses a distinct path to avoid a route
    # conflict between the two unrelated meanings of "health".
    @app.route("/api/health-check", methods=["GET"])
    def health_check():
        return {"success": True, "message": "RoutineX backend is running", "data": {"status": "ok"}}, 200

    return app


def _init_extensions(app: Flask):
    db.init_app(app)
    jwt.init_app(app)
    bcrypt.init_app(app)
    cors.init_app(app, resources={r"/api/*": {"origins": app.config.get("CORS_ORIGINS", "*")}})

    # Ensure every model (Auth, Productivity, Wellness, ...) is imported
    # so SQLAlchemy's metadata is complete, then create tables if they
    # don't exist yet (dev convenience; production should use proper
    # migrations, e.g. Flask-Migrate/Alembic).
    with app.app_context():
        from app import models  # noqa: F401
        db.create_all()

    if app.config.get("UPLOAD_FOLDER"):
        os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)


def _register_jwt_callbacks(app: Flask):
    from app.models.token_blocklist import TokenBlocklist

    @jwt.token_in_blocklist_loader
    def check_if_token_revoked(jwt_header, jwt_payload):
        jti = jwt_payload["jti"]
        token = TokenBlocklist.query.filter_by(jti=jti).first()
        return token is not None

    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return error_response(message="The token has expired", status_code=401)

    @jwt.invalid_token_loader
    def invalid_token_callback(reason):
        return error_response(message="Invalid authentication token", status_code=401)

    @jwt.unauthorized_loader
    def missing_token_callback(reason):
        return error_response(message="Authentication token is missing", status_code=401)

    @jwt.revoked_token_loader
    def revoked_token_callback(jwt_header, jwt_payload):
        return error_response(message="The token has been revoked. Please log in again", status_code=401)

    @jwt.needs_fresh_token_loader
    def not_fresh_token_callback(jwt_header, jwt_payload):
        return error_response(message="A fresh token is required for this action", status_code=401)


def _require_jwt():
    from flask_jwt_extended import verify_jwt_in_request
    verify_jwt_in_request()


def _register_protected(app: Flask, bp, url_prefix=None):
    """
    Register a blueprint that requires a valid JWT access token on every
    one of its routes.

    Flask requires before_request hooks to be attached *before* a
    blueprint is registered on the app (attaching afterwards raises
    AssertionError), so protection is applied here, immediately before
    app.register_blueprint(). This is done centrally for every
    non-Auth blueprint instead of adding @jwt_required() to every
    individual view function across four different modules, so none of
    the original route files needed a decorator added to each endpoint.
    """
    bp.before_request(_require_jwt)
    app.register_blueprint(bp, url_prefix=url_prefix)


def _register_blueprints(app: Flask):
    # ---- Auth (Team Member 1) --------------------------------------------
    # Registration/login/refresh must be reachable without a token, so
    # Auth is the one blueprint that is NOT wrapped in _register_protected.
    from app.routes.auth import auth_bp

    app.register_blueprint(auth_bp, url_prefix="/api/auth")

    # ---- Profile / Preferences (Team Member 1, JWT-protected) -----------
    from app.routes.profile import profile_bp
    from app.routes.preferences import preferences_bp

    _register_protected(app, profile_bp, url_prefix="/api/profile")
    _register_protected(app, preferences_bp, url_prefix="/api/preferences")

    # ---- Productivity (Team Member 2) ------------------------------------
    from app.routes.dashboard import dashboard_bp
    from app.routes.goals import goals_bp
    from app.routes.planner import planner_bp
    from app.routes.tasks import tasks_bp
    from app.routes.calendar import calendar_bp
    from app.routes.reminders import reminders_bp
    from app.routes.study import study_bp
    from app.routes.work import work_bp

    _register_protected(app, dashboard_bp, url_prefix="/api/dashboard")
    _register_protected(app, goals_bp, url_prefix="/api/goals")
    _register_protected(app, planner_bp, url_prefix="/api/planner")
    _register_protected(app, tasks_bp, url_prefix="/api/tasks")
    _register_protected(app, calendar_bp, url_prefix="/api/calendar")
    _register_protected(app, reminders_bp, url_prefix="/api/reminders")
    _register_protected(app, study_bp, url_prefix="/api/study")
    _register_protected(app, work_bp, url_prefix="/api/work")

    # ---- Wellness + Finance (Team Member 3) ------------------------------
    # Each of these blueprints already declares its own url_prefix
    # (e.g. "/api/mood", "/api/budgets"), so no prefix is passed here.
    from app.routes.nutrition_routes import nutrition_bp
    from app.routes.water_routes import water_bp
    from app.routes.habit_routes import habit_bp
    from app.routes.sleep_routes import sleep_bp
    from app.routes.mood_routes import mood_bp
    from app.routes.weight_routes import weight_bp
    from app.routes.health_routes import health_bp
    from app.routes.expense_routes import expense_bp
    from app.routes.budget_routes import budget_bp
    from app.routes.income_routes import income_bp
    from app.routes.selfcare_routes import selfcare_bp
    from app.routes.vault_routes import vault_bp

    for bp in (
        nutrition_bp, water_bp, habit_bp, sleep_bp, mood_bp, weight_bp,
        health_bp, expense_bp, budget_bp, income_bp, selfcare_bp, vault_bp,
    ):
        _register_protected(app, bp)

    # ---- Analytics + AI + Settings (Team Member 4) -----------------------
    # Settings is served by the Auth module's existing Profile/Preferences
    # API above; no separate Settings blueprint was provided in this
    # integration pass. No AI blueprint was included in the source
    # project either, so only Analytics is wired here.
    from app.analytics import analytics_bp

    _register_protected(app, analytics_bp, url_prefix="/api/analytics")
