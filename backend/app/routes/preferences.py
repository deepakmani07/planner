"""
Preferences blueprint: view/update the authenticated user's app
preferences (theme, language, notifications, timezone, daily goal).
All endpoints are prefixed with /api/preferences and require a valid
access token.
"""

from flask import Blueprint, request
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.extensions import db
from app.models.user_preferences import UserPreferences
from app.utils.responses import success_response
from app.utils.exceptions import ValidationError
from app.utils.validators import validate_preferences_update

preferences_bp = Blueprint("preferences", __name__)


def _get_or_create_preferences(user_id):
    preferences = UserPreferences.query.filter_by(user_id=user_id).first()
    if not preferences:
        preferences = UserPreferences(user_id=user_id)
        db.session.add(preferences)
        db.session.commit()
    return preferences


@preferences_bp.route("", methods=["GET"])
@jwt_required()
def get_preferences():
    user_id = get_jwt_identity()
    preferences = _get_or_create_preferences(user_id)
    return success_response(message="Preferences fetched successfully", data=preferences.to_dict())


@preferences_bp.route("", methods=["PUT"])
@jwt_required()
def update_preferences():
    user_id = get_jwt_identity()
    data = request.get_json(silent=True) or {}

    errors = validate_preferences_update(data)
    if errors:
        raise ValidationError(errors=errors)

    preferences = _get_or_create_preferences(user_id)

    for field in (
        "theme",
        "language",
        "timezone",
        "notifications_enabled",
        "email_notifications",
        "daily_goal_minutes",
    ):
        if field in data:
            setattr(preferences, field, data[field])

    db.session.commit()

    return success_response(message="Preferences updated successfully", data=preferences.to_dict())


@preferences_bp.route("/reset", methods=["POST"])
@jwt_required()
def reset_preferences():
    user_id = get_jwt_identity()
    preferences = _get_or_create_preferences(user_id)

    preferences.theme = "system"
    preferences.language = "en"
    preferences.timezone = "UTC"
    preferences.notifications_enabled = True
    preferences.email_notifications = True
    preferences.daily_goal_minutes = 60

    db.session.commit()

    return success_response(message="Preferences reset to defaults", data=preferences.to_dict())
