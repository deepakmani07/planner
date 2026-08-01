"""
Lightweight, dependency-free request validation helpers shared by every
productivity blueprint. Raises ValidationError on failure so routes can
catch a single exception type and return a consistent 400 response.
"""

from datetime import datetime, date, time

from flask_jwt_extended import get_jwt_identity


def get_current_user_id():
    """Returns the authenticated user's id from the JWT access token.
    Every productivity blueprint is protected by @jwt_required() (wired
    centrally in app/__init__.py), so this is always available inside
    a request handler."""
    return get_jwt_identity()


class ValidationError(Exception):
    def __init__(self, message, field=None):
        super().__init__(message)
        self.message = message
        self.field = field


def require_fields(payload, fields):
    """Ensure every field in `fields` is present and non-empty in payload."""
    if not isinstance(payload, dict):
        raise ValidationError("Request body must be a JSON object")
    missing = [f for f in fields if payload.get(f) in (None, "", [])]
    if missing:
        raise ValidationError(f"Missing required field(s): {', '.join(missing)}")


def validate_choice(value, choices, field_name):
    if value is not None and value not in choices:
        raise ValidationError(
            f"Invalid value for '{field_name}'. Must be one of: {', '.join(choices)}",
            field=field_name,
        )
    return value


def validate_string_length(value, field_name, max_length=255, min_length=1):
    if value is None:
        return value
    if not isinstance(value, str):
        raise ValidationError(f"'{field_name}' must be a string", field=field_name)
    if not (min_length <= len(value.strip()) <= max_length):
        raise ValidationError(
            f"'{field_name}' must be between {min_length} and {max_length} characters",
            field=field_name,
        )
    return value.strip()


def parse_date(value, field_name="date"):
    """Accepts 'YYYY-MM-DD' strings; returns a date object."""
    if value is None:
        return None
    if isinstance(value, date):
        return value
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        raise ValidationError(f"'{field_name}' must be in YYYY-MM-DD format", field=field_name)


def parse_time(value, field_name="time"):
    """Accepts 'HH:MM' (24hr) strings; returns a time object."""
    if value is None:
        return None
    if isinstance(value, time):
        return value
    try:
        return datetime.strptime(value, "%H:%M").time()
    except (ValueError, TypeError):
        raise ValidationError(f"'{field_name}' must be in HH:MM format", field=field_name)


def parse_datetime(value, field_name="datetime"):
    """Accepts ISO 8601 'YYYY-MM-DDTHH:MM' or 'YYYY-MM-DD HH:MM:SS' strings."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            return datetime.strptime(value, fmt)
        except (ValueError, TypeError):
            continue
    raise ValidationError(f"'{field_name}' must be a valid ISO datetime", field=field_name)


def validate_int_range(value, field_name, min_value=None, max_value=None):
    if value is None:
        return value
    try:
        value = int(value)
    except (ValueError, TypeError):
        raise ValidationError(f"'{field_name}' must be an integer", field=field_name)
    if min_value is not None and value < min_value:
        raise ValidationError(f"'{field_name}' must be >= {min_value}", field=field_name)
    if max_value is not None and value > max_value:
        raise ValidationError(f"'{field_name}' must be <= {max_value}", field=field_name)
    return value


def validate_positive_number(value, field_name):
    if value is None:
        return value
    try:
        value = float(value)
    except (ValueError, TypeError):
        raise ValidationError(f"'{field_name}' must be a number", field=field_name)
    if value < 0:
        raise ValidationError(f"'{field_name}' cannot be negative", field=field_name)
    return value
