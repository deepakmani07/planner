"""
Analytics Module — RoutineX
Owned by: Team Member 4

Exposes the `analytics_bp` Blueprint, mounted at /api/analytics by the
application factory (app/__init__.py). This module only *reads* data
owned by the Productivity and Wellness modules through the shared
models in `app.models` — it never writes to their tables.

Integration note (post-merge): this blueprint originally used
Flask-Login for auth and rendered a server-side Jinja template for the
dashboard page. Since the merged project's Auth module uses JWT
(flask_jwt_extended) and every other module ships a static HTML/CSS/JS
frontend (not server-rendered templates), this module was adapted to
match: routes.py now uses @jwt_required()/get_jwt_identity(), and the
dashboard page itself lives at frontend/analytics/dashboard.html,
fetching these JSON endpoints with fetch() + an Authorization header
(exactly like the Productivity and Wellness frontends).
"""

from flask import Blueprint

analytics_bp = Blueprint("analytics", __name__)

from app.analytics import routes  # noqa: E402,F401  (registers routes on import)
