"""
Helpers to build consistent JSON API responses.

This file merges two originally-separate response modules that used
different function names, so both can coexist without collision:

  - RoutineX_backend (Auth/Profile/Preferences) used:
        success_response(message="Success", data=None, status_code=200)
        error_response(message="Something went wrong", status_code=400, errors=None)

  - RoutineX_Productivity (Goals/Tasks/Planner/Calendar/Reminders/Study/
    Work/Dashboard) used:
        success(data=None, message=None, status_code=200)
        error(message, status_code=400, details=None)

Wellness's response helpers had the SAME names as Auth's
(`success_response`/`error_response`) but a different parameter order,
so they were kept in their own module instead (see
app/utils/wellness_responses.py) to avoid silently breaking either
module's call sites.
"""

from flask import jsonify


# ---- Auth / Profile / Preferences shape --------------------------------

def success_response(message="Success", data=None, status_code=200):
    payload = {
        "success": True,
        "message": message,
        "data": data,
        "errors": None,
    }
    return jsonify(payload), status_code


def error_response(message="Something went wrong", status_code=400, errors=None):
    payload = {
        "success": False,
        "message": message,
        "data": None,
        "errors": errors,
    }
    return jsonify(payload), status_code


# ---- Productivity shape --------------------------------------------------

def success(data=None, message=None, status_code=200):
    payload = {"success": True}
    if message is not None:
        payload["message"] = message
    if data is not None:
        payload["data"] = data
    return jsonify(payload), status_code


def error(message, status_code=400, details=None):
    payload = {"success": False, "error": message}
    if details is not None:
        payload["details"] = details
    return jsonify(payload), status_code
