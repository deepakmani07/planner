"""
Standardized JSON response helpers so every endpoint in this module
returns a consistent shape:

Success: {"success": true, "data": ..., "message": "..."}
Error:   {"success": false, "error": "...", "details": {...optional...}}
"""

from flask import jsonify


def success_response(data=None, message="Success", status_code=200):
    payload = {"success": True, "message": message, "data": data}
    return jsonify(payload), status_code


def error_response(message="Something went wrong", status_code=400, details=None):
    payload = {"success": False, "error": message}
    if details:
        payload["details"] = details
    return jsonify(payload), status_code
