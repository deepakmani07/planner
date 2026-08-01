"""
Global error handlers.

Registered once in the application factory so every blueprint benefits
from the same consistent JSON error format, instead of each route
handling its own try/except boilerplate.
"""

import logging
from flask import Flask
from werkzeug.exceptions import HTTPException
from sqlalchemy.exc import SQLAlchemyError

from app.utils.exceptions import APIError
from app.utils.responses import error_response

logger = logging.getLogger("routinex")


def register_error_handlers(app: Flask):

    @app.errorhandler(APIError)
    def handle_api_error(err: APIError):
        return error_response(message=err.message, status_code=err.status_code, errors=err.errors)

    @app.errorhandler(HTTPException)
    def handle_http_exception(err: HTTPException):
        return error_response(message=err.description, status_code=err.code)

    @app.errorhandler(SQLAlchemyError)
    def handle_db_error(err: SQLAlchemyError):
        logger.exception("Database error")
        return error_response(message="A database error occurred", status_code=500)

    @app.errorhandler(404)
    def handle_404(err):
        return error_response(message="The requested resource was not found", status_code=404)

    @app.errorhandler(405)
    def handle_405(err):
        return error_response(message="Method not allowed on this endpoint", status_code=405)

    @app.errorhandler(Exception)
    def handle_unexpected_error(err: Exception):
        logger.exception("Unhandled exception")
        return error_response(message="An unexpected server error occurred", status_code=500)
