"""
Profile blueprint: view/update the authenticated user's profile and
change their password. All endpoints are prefixed with /api/profile
and require a valid access token.
"""

from flask import Blueprint, request
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.extensions import db
from app.models.user import User
from app.utils.responses import success_response
from app.utils.exceptions import ValidationError, NotFoundError, AuthenticationError, ConflictError
from app.utils.validators import validate_profile_update, validate_password_change

profile_bp = Blueprint("profile", __name__)


def _get_current_user():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if not user:
        raise NotFoundError(message="User not found")
    return user


@profile_bp.route("", methods=["GET"])
@jwt_required()
def get_profile():
    user = _get_current_user()
    return success_response(message="Profile fetched successfully", data=user.to_dict(include_preferences=True))


@profile_bp.route("", methods=["PUT"])
@jwt_required()
def update_profile():
    user = _get_current_user()
    data = request.get_json(silent=True) or {}

    errors = validate_profile_update(data)
    if errors:
        raise ValidationError(errors=errors)

    if "name" in data:
        user.name = data["name"].strip()

    if "email" in data:
        new_email = data["email"].strip().lower()
        if new_email != user.email:
            if User.query.filter(User.email == new_email, User.id != user.id).first():
                raise ConflictError(message="This email is already in use")
            user.email = new_email
            user.is_email_verified = False

    if "bio" in data:
        user.bio = data["bio"]

    if "avatar_url" in data:
        user.avatar_url = data["avatar_url"]

    db.session.commit()

    return success_response(message="Profile updated successfully", data=user.to_dict())


@profile_bp.route("/change-password", methods=["POST"])
@jwt_required()
def change_password():
    user = _get_current_user()
    data = request.get_json(silent=True) or {}

    errors = validate_password_change(data)
    if errors:
        raise ValidationError(errors=errors)

    if not user.check_password(data["current_password"]):
        raise AuthenticationError(message="Current password is incorrect")

    user.set_password(data["new_password"])
    db.session.commit()

    return success_response(message="Password changed successfully")


@profile_bp.route("", methods=["DELETE"])
@jwt_required()
def deactivate_account():
    """Soft-delete: deactivates the account rather than removing data."""
    user = _get_current_user()
    user.is_active = False
    db.session.commit()
    return success_response(message="Account deactivated successfully")
