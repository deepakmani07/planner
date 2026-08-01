"""
Lightweight, dependency-free input validation helpers.

Each validate_* function returns a list of human-readable error strings.
An empty list means the input is valid. Routes call these and raise
ValidationError(errors=...) when the list is non-empty.
"""

import re

EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")

VALID_THEMES = {"light", "dark", "system"}
VALID_LANGUAGES = {"en", "hi", "ta", "es", "fr", "de"}


def is_valid_email(email):
    return bool(email) and bool(EMAIL_REGEX.match(email.strip()))


def validate_password_strength(password):
    """Returns a list of error messages for a weak/invalid password."""
    errors = []
    if not password or not isinstance(password, str):
        errors.append("Password is required")
        return errors
    if len(password) < 8:
        errors.append("Password must be at least 8 characters long")
    if not re.search(r"[A-Z]", password):
        errors.append("Password must contain at least one uppercase letter")
    if not re.search(r"[a-z]", password):
        errors.append("Password must contain at least one lowercase letter")
    if not re.search(r"[0-9]", password):
        errors.append("Password must contain at least one digit")
    return errors


def validate_registration_data(data):
    errors = []
    if not data:
        return ["Request body is required"]

    name = data.get("name", "")
    email = data.get("email", "")
    password = data.get("password", "")

    if not name or not str(name).strip():
        errors.append("Name is required")
    elif len(str(name).strip()) < 2:
        errors.append("Name must be at least 2 characters long")
    elif len(str(name).strip()) > 100:
        errors.append("Name must not exceed 100 characters")

    if not email or not str(email).strip():
        errors.append("Email is required")
    elif not is_valid_email(str(email).strip()):
        errors.append("Email format is invalid")

    errors.extend(validate_password_strength(password))

    return errors


def validate_login_data(data):
    errors = []
    if not data:
        return ["Request body is required"]

    email = data.get("email")
    if not email or (isinstance(email, str) and not email.strip()):
        errors.append("Email is required")
    if not data.get("password"):
        errors.append("Password is required")

    return errors


def validate_profile_update(data):
    errors = []
    if not data:
        return ["Request body is required"]

    if "name" in data:
        name = data.get("name")
        if not name or not str(name).strip():
            errors.append("Name cannot be empty")
        elif len(str(name).strip()) < 2:
            errors.append("Name must be at least 2 characters long")
        elif len(str(name).strip()) > 100:
            errors.append("Name must not exceed 100 characters")

    if "email" in data:
        email = data.get("email")
        if not email or not is_valid_email(str(email).strip()):
            errors.append("Email format is invalid")

    if "bio" in data and data.get("bio") is not None:
        if len(str(data.get("bio"))) > 500:
            errors.append("Bio must not exceed 500 characters")

    return errors


def validate_password_change(data):
    errors = []
    if not data:
        return ["Request body is required"]

    if not data.get("current_password"):
        errors.append("Current password is required")

    new_password = data.get("new_password")
    errors.extend(validate_password_strength(new_password))

    return errors


def validate_preferences_update(data):
    errors = []
    if not data:
        return ["Request body is required"]

    if "theme" in data and data.get("theme") not in VALID_THEMES:
        errors.append(f"Theme must be one of: {', '.join(sorted(VALID_THEMES))}")

    if "language" in data and data.get("language") not in VALID_LANGUAGES:
        errors.append(f"Language must be one of: {', '.join(sorted(VALID_LANGUAGES))}")

    if "notifications_enabled" in data and not isinstance(data.get("notifications_enabled"), bool):
        errors.append("notifications_enabled must be true or false")

    if "email_notifications" in data and not isinstance(data.get("email_notifications"), bool):
        errors.append("email_notifications must be true or false")

    if "timezone" in data:
        tz = data.get("timezone")
        if not tz or not isinstance(tz, str) or len(tz) > 64:
            errors.append("timezone must be a valid string up to 64 characters")

    if "daily_goal_minutes" in data and data.get("daily_goal_minutes") is not None:
        try:
            value = int(data.get("daily_goal_minutes"))
            if value < 0 or value > 1440:
                errors.append("daily_goal_minutes must be between 0 and 1440")
        except (ValueError, TypeError):
            errors.append("daily_goal_minutes must be a number")

    return errors

