"""
Configuration classes for the merged RoutineX backend.

Merged from:
  - RoutineX_backend/app/config.py       (SECRET_KEY, JWT_*, CORS_ORIGINS)
  - RoutineX_Productivity/backend/config.py  (same shape, kept for reference)
  - RoutineX_Wellness/backend/config.py   (UPLOAD_FOLDER, MAX_CONTENT_LENGTH,
                                            ALLOWED_UPLOAD_EXTENSIONS for the Vault module)

Environment variables are loaded from a .env file (see .env.example).
Select the active config via FLASK_ENV (development | production | testing).
"""

import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))  # backend/


class BaseConfig:
    """Common configuration shared across all environments."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key")

    # SQLAlchemy
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # JWT (Auth module)
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "dev-jwt-secret-key")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(
        minutes=int(os.environ.get("JWT_ACCESS_TOKEN_EXPIRES_MINUTES", 60))
    )
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(
        days=int(os.environ.get("JWT_REFRESH_TOKEN_EXPIRES_DAYS", 30))
    )
    JWT_ERROR_MESSAGE_KEY = "message"
    JWT_BLOCKLIST_ENABLED = True
    JWT_BLOCKLIST_TOKEN_CHECKS = ["access", "refresh"]

    # CORS (frontend is deployed separately on Vercel)
    CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "*").split(",")

    JSON_SORT_KEYS = False

    # Document Vault file upload settings (Wellness module)
    UPLOAD_FOLDER = os.environ.get(
        "UPLOAD_FOLDER", os.path.join(BASE_DIR, "instance", "uploads")
    )
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10 MB max upload size
    ALLOWED_UPLOAD_EXTENSIONS = {
        "pdf", "doc", "docx", "jpg", "jpeg", "png", "txt", "xlsx", "csv"
    }


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", f"sqlite:///{os.path.join(BASE_DIR, 'instance', 'routinex_dev.db')}"
    )


class ProductionConfig(BaseConfig):
    DEBUG = False
    # Render/Heroku-style PostgreSQL URLs sometimes use 'postgres://'; SQLAlchemy needs 'postgresql://'
    _db_url = os.environ.get("DATABASE_URL", "")
    if _db_url.startswith("postgres://"):
        _db_url = _db_url.replace("postgres://", "postgresql://", 1)
    SQLALCHEMY_DATABASE_URI = _db_url


class TestingConfig(BaseConfig):
    TESTING = True
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=5)


config_by_name = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
}


def get_config():
    env = os.environ.get("FLASK_ENV", "development")
    return config_by_name.get(env, DevelopmentConfig)
