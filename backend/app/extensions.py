"""
Flask extension instances — RoutineX (merged backend).

Instantiated here (without an app) and initialized inside the
application factory (app/__init__.py) via extension.init_app(app).
This avoids circular imports between models, routes, and the app
factory.

Merged from:
  - RoutineX_backend/app/extensions.py      (db, jwt, bcrypt, cors)
  - RoutineX_Productivity/backend/app/extensions.py  (db, cors — same db instance now)
  - RoutineX_Wellness/backend/extensions.py  (db — same db instance now)
"""

from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from flask_bcrypt import Bcrypt
from flask_cors import CORS

db = SQLAlchemy()
jwt = JWTManager()
bcrypt = Bcrypt()
cors = CORS()
