"""
Custom application exceptions.

Raising APIError (or a subclass) anywhere in a route will be caught by the
global error handler registered in app/utils/error_handlers.py and turned
into a consistent JSON error response.
"""


class APIError(Exception):
    """Base class for all handled application errors."""

    status_code = 400

    def __init__(self, message="An error occurred", status_code=None, errors=None):
        super().__init__(message)
        self.message = message
        self.errors = errors
        if status_code is not None:
            self.status_code = status_code


class ValidationError(APIError):
    status_code = 422

    def __init__(self, message="Validation failed", errors=None):
        super().__init__(message=message, status_code=422, errors=errors)


class AuthenticationError(APIError):
    status_code = 401

    def __init__(self, message="Authentication failed"):
        super().__init__(message=message, status_code=401)


class AuthorizationError(APIError):
    status_code = 403

    def __init__(self, message="You do not have permission to perform this action"):
        super().__init__(message=message, status_code=403)


class NotFoundError(APIError):
    status_code = 404

    def __init__(self, message="Resource not found"):
        super().__init__(message=message, status_code=404)


class ConflictError(APIError):
    status_code = 409

    def __init__(self, message="Resource already exists"):
        super().__init__(message=message, status_code=409)
