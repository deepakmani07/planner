"""
Reusable, dependency-free validation helpers shared across all
Team Member 3 tracker modules (Nutrition, Water, Habit, Sleep, Mood,
Weight, Health, Expense, Budget, Income, Self Care, Document Vault).

Each function raises ValidationError on failure so routes can do:

    try:
        validate_required_fields(payload, ["name", "amount"])
    except ValidationError as e:
        return error_response(str(e), 422)
"""

from datetime import datetime

from flask_jwt_extended import get_jwt_identity


class ValidationError(Exception):
    """Raised when incoming request data fails validation."""
    pass


def validate_required_fields(payload, required_fields):
    if not isinstance(payload, dict):
        raise ValidationError("Request body must be a JSON object.")
    missing = [f for f in required_fields if payload.get(f) in (None, "")]
    if missing:
        raise ValidationError(f"Missing required field(s): {', '.join(missing)}")


def validate_positive_number(value, field_name="value"):
    try:
        num = float(value)
    except (TypeError, ValueError):
        raise ValidationError(f"'{field_name}' must be a number.")
    if num < 0:
        raise ValidationError(f"'{field_name}' must be a positive number.")
    return num


def validate_int(value, field_name="value", min_value=None, max_value=None):
    try:
        num = int(value)
    except (TypeError, ValueError):
        raise ValidationError(f"'{field_name}' must be an integer.")
    if min_value is not None and num < min_value:
        raise ValidationError(f"'{field_name}' must be >= {min_value}.")
    if max_value is not None and num > max_value:
        raise ValidationError(f"'{field_name}' must be <= {max_value}.")
    return num


def validate_date_string(value, field_name="date", fmt="%Y-%m-%d"):
    """Validates and returns a date object from an ISO date string."""
    if not value:
        raise ValidationError(f"'{field_name}' is required and must be in {fmt} format.")
    try:
        return datetime.strptime(value, fmt).date()
    except ValueError:
        raise ValidationError(f"'{field_name}' must be a valid date in {fmt} format.")


def validate_choice(value, choices, field_name="value"):
    if value not in choices:
        raise ValidationError(
            f"'{field_name}' must be one of: {', '.join(sorted(choices))}."
        )
    return value


def validate_string_length(value, field_name="value", min_len=1, max_len=255):
    if not isinstance(value, str):
        raise ValidationError(f"'{field_name}' must be a string.")
    if not (min_len <= len(value.strip()) <= max_len):
        raise ValidationError(
            f"'{field_name}' must be between {min_len} and {max_len} characters."
        )
    return value.strip()


def get_user_id(source=None):
    """
    Integration note: this used to accept an explicit 'user_id' from
    the request (query param / JSON body) as a stand-in until the Auth
    module was merged. Auth is now merged, so every tracker endpoint is
    protected by @jwt_required() (wired centrally in app/__init__.py)
    and this simply returns the authenticated user's id from their
    access token. The `source` argument is accepted (and ignored) so
    every existing call site (`get_user_id(request.args)`,
    `get_user_id(payload)`, etc.) keeps working unchanged.
    """
    identity = get_jwt_identity()
    if identity is None:
        raise ValidationError("Authentication required.")
    return identity
