"""
Auth blueprint: registration, login, logout, and token refresh.

All endpoints are prefixed with /api/auth (see app/__init__.py).
"""

from datetime import datetime, timezone

from flask import Blueprint, request
from flask_jwt_extended import (
    create_access_token,
    create_refresh_token,
    get_jwt,
    get_jwt_identity,
    jwt_required,
)

from app.extensions import db
from app.models.user import User
from app.models.user_preferences import UserPreferences
from app.models.token_blocklist import TokenBlocklist
from app.utils.responses import success_response
from app.utils.exceptions import ValidationError, AuthenticationError, ConflictError
from app.utils.validators import validate_registration_data, validate_login_data

auth_bp = Blueprint("auth", __name__)


def _issue_tokens(user: User):
    access_token = create_access_token(identity=user.id)
    refresh_token = create_refresh_token(identity=user.id)
    return access_token, refresh_token


@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}

    errors = validate_registration_data(data)
    if errors:
        raise ValidationError(errors=errors)

    email = data["email"].strip().lower()

    if User.query.filter_by(email=email).first():
        raise ConflictError(message="An account with this email already exists")

    user = User(name=data["name"].strip(), email=email)
    user.set_password(data["password"])

    db.session.add(user)
    db.session.flush()  # get user.id before commit

    # Create default preferences for the new user
    preferences = UserPreferences(user_id=user.id)
    db.session.add(preferences)

    db.session.commit()

    access_token, refresh_token = _issue_tokens(user)

    return success_response(
        message="Account created successfully",
        data={
            "user": user.to_dict(include_preferences=True),
            "access_token": access_token,
            "refresh_token": refresh_token,
        },
        status_code=201,
    )


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}

    errors = validate_login_data(data)
    if errors:
        raise ValidationError(errors=errors)

    email = data["email"].strip().lower()
    password = data["password"]

    user = User.query.filter_by(email=email).first()

    if not user or not user.check_password(password):
        raise AuthenticationError(message="Invalid email or password")

    if not user.is_active:
        raise AuthenticationError(message="This account has been deactivated")

    access_token, refresh_token = _issue_tokens(user)

    return success_response(
        message="Login successful",
        data={
            "user": user.to_dict(include_preferences=True),
            "access_token": access_token,
            "refresh_token": refresh_token,
        },
    )


@auth_bp.route("/refresh", methods=["POST"])
@jwt_required(refresh=True)
def refresh():
    identity = get_jwt_identity()
    access_token = create_access_token(identity=identity)
    return success_response(message="Token refreshed", data={"access_token": access_token})


@auth_bp.route("/logout", methods=["POST"])
@jwt_required(verify_type=False)
def logout():
    token = get_jwt()
    jti = token["jti"]
    token_type = token["type"]
    user_id = get_jwt_identity()

    db.session.add(
        TokenBlocklist(
            jti=jti,
            token_type=token_type,
            user_id=user_id,
            created_at=datetime.now(timezone.utc),
        )
    )
    db.session.commit()

    return success_response(message="Logged out successfully")
