"""
Analytics Module — Routes
Owned by: Team Member 4

REST endpoints mounted at /api/analytics by the application factory.
Protected centrally via Blueprint.before_request in app/__init__.py
(_protect_blueprints), same as every other non-Auth blueprint in the
project — no @jwt_required() decorator is needed on each view, but
get_jwt_identity() is still used to scope every query to the caller.
"""

from flask import jsonify, request, Response
from flask_jwt_extended import get_jwt_identity

from app.analytics import analytics_bp
from app.analytics import services
from app.analytics.utils import report_to_csv_bytes, report_to_json_bytes


def _error(message, status=400):
    return jsonify({"success": False, "error": message}), status


def _ok(data):
    return jsonify({"success": True, "data": data})


def _validate_period(period):
    if period not in ("weekly", "monthly"):
        return None, _error("Invalid 'period'. Must be 'weekly' or 'monthly'.", 422)
    return period, None


# ---------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------

@analytics_bp.route("/summary", methods=["GET"])
def dashboard_summary():
    try:
        data = services.get_dashboard_summary(get_jwt_identity())
        return _ok(data)
    except Exception as exc:  # pragma: no cover - defensive
        return _error(f"Failed to build summary: {exc}", 500)


# ---------------------------------------------------------------------
# Charts
# ---------------------------------------------------------------------

@analytics_bp.route("/charts/task-trend", methods=["GET"])
def chart_task_trend():
    try:
        days = request.args.get("days", default=14, type=int)
        if days is None or days < 1 or days > 90:
            return _error("'days' must be an integer between 1 and 90.", 422)
        return _ok(services.get_task_completion_trend(get_jwt_identity(), days=days))
    except Exception as exc:
        return _error(f"Failed to build task trend: {exc}", 500)


@analytics_bp.route("/charts/category-breakdown", methods=["GET"])
def chart_category_breakdown():
    try:
        return _ok(services.get_category_breakdown(get_jwt_identity()))
    except Exception as exc:
        return _error(f"Failed to build category breakdown: {exc}", 500)


@analytics_bp.route("/charts/wellness-trend", methods=["GET"])
def chart_wellness_trend():
    try:
        days = request.args.get("days", default=14, type=int)
        if days is None or days < 1 or days > 90:
            return _error("'days' must be an integer between 1 and 90.", 422)
        return _ok(services.get_wellness_trend(get_jwt_identity(), days=days))
    except Exception as exc:
        return _error(f"Failed to build wellness trend: {exc}", 500)


@analytics_bp.route("/charts/study-breakdown", methods=["GET"])
def chart_study_breakdown():
    try:
        days = request.args.get("days", default=30, type=int)
        if days is None or days < 1 or days > 365:
            return _error("'days' must be an integer between 1 and 365.", 422)
        return _ok(services.get_study_time_breakdown(get_jwt_identity(), days=days))
    except Exception as exc:
        return _error(f"Failed to build study breakdown: {exc}", 500)


@analytics_bp.route("/charts/finance-overview", methods=["GET"])
def chart_finance_overview():
    try:
        days = request.args.get("days", default=30, type=int)
        if days is None or days < 1 or days > 365:
            return _error("'days' must be an integer between 1 and 365.", 422)
        return _ok(services.get_finance_overview(get_jwt_identity(), days=days))
    except Exception as exc:
        return _error(f"Failed to build finance overview: {exc}", 500)


@analytics_bp.route("/charts/habit-consistency", methods=["GET"])
def chart_habit_consistency():
    try:
        days = request.args.get("days", default=30, type=int)
        if days is None or days < 1 or days > 365:
            return _error("'days' must be an integer between 1 and 365.", 422)
        return _ok(services.get_habit_consistency(get_jwt_identity(), days=days))
    except Exception as exc:
        return _error(f"Failed to build habit consistency: {exc}", 500)


# ---------------------------------------------------------------------
# Reports
# ---------------------------------------------------------------------

@analytics_bp.route("/reports/<string:period>", methods=["GET"])
def report(period):
    period, err = _validate_period(period)
    if err:
        return err
    try:
        return _ok(services.generate_report(get_jwt_identity(), period=period))
    except Exception as exc:
        return _error(f"Failed to generate report: {exc}", 500)


# ---------------------------------------------------------------------
# AI Insights
# ---------------------------------------------------------------------

@analytics_bp.route("/insights", methods=["GET"])
def insights():
    try:
        return _ok(services.generate_ai_insights(get_jwt_identity()))
    except Exception as exc:
        return _error(f"Failed to generate insights: {exc}", 500)


# ---------------------------------------------------------------------
# Export
# ---------------------------------------------------------------------

@analytics_bp.route("/export/csv", methods=["GET"])
def export_csv():
    period = request.args.get("period", default="weekly")
    period, err = _validate_period(period)
    if err:
        return err
    try:
        rpt = services.generate_report(get_jwt_identity(), period=period)
        payload = report_to_csv_bytes(rpt)
        return Response(
            payload,
            mimetype="text/csv",
            headers={
                "Content-Disposition": f"attachment; filename=routinex_analytics_{period}.csv"
            },
        )
    except Exception as exc:
        return _error(f"Failed to export CSV: {exc}", 500)


@analytics_bp.route("/export/json", methods=["GET"])
def export_json():
    period = request.args.get("period", default="weekly")
    period, err = _validate_period(period)
    if err:
        return err
    try:
        rpt = services.generate_report(get_jwt_identity(), period=period)
        payload = report_to_json_bytes(rpt)
        return Response(
            payload,
            mimetype="application/json",
            headers={
                "Content-Disposition": f"attachment; filename=routinex_analytics_{period}.json"
            },
        )
    except Exception as exc:
        return _error(f"Failed to export JSON: {exc}", 500)
