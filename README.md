# RoutineX
**Your Personal Productivity & Wellness Companion**

A full-stack productivity and wellness platform built by a 5-person team and merged into a single, production-ready project.

- **Frontend:** HTML / CSS / JavaScript (no build step) — deploys to **Vercel**
- **Backend:** Python Flask REST API — deploys to **Render**
- **Database:** SQLite (development) / PostgreSQL (production)
- **Auth:** JWT (access + refresh tokens), bcrypt password hashing

---

## What's included

| Module | Owner | Feature area |
|---|---|---|
| Auth, Profile, Preferences | Team Member 1 | Register/login/logout/refresh, profile editing, password change, app preferences (theme/language/notifications) |
| Productivity | Team Member 2 | Dashboard, Goals, Planner, Tasks, Calendar, Reminders, Study Tracker, Work Tracker |
| Wellness + Finance | Team Member 3 | Nutrition, Water, Habits, Sleep, Mood, Weight, Health vitals, Self-Care, Expenses, Budgets, Income, Document Vault |
| Analytics | Team Member 4 | Cross-module dashboard summary, charts, weekly/monthly reports, rule-based insights, CSV/JSON export |

**Not included in this integration** (not present in the source upload, so nothing was invented to fill the gap): a dedicated **AI** module, and a standalone **Settings** frontend beyond what's built here. "Settings" in the merged app is served by the Auth module's existing `/api/profile` + `/api/preferences` endpoints, with a thin frontend page added during integration (`frontend/settings/`) so those APIs are actually reachable from the UI.

---

## Project structure

```
RoutineX/
├── backend/
│   ├── app/
│   │   ├── __init__.py        # application factory — registers every blueprint
│   │   ├── config.py          # merged config (dev/prod/testing)
│   │   ├── extensions.py      # db, jwt, bcrypt, cors (single shared instances)
│   │   ├── models/            # every SQLAlchemy model, one shared metadata
│   │   ├── routes/            # Auth, Productivity, Wellness route blueprints
│   │   ├── analytics/         # Analytics blueprint (services/routes/utils)
│   │   └── utils/             # response helpers, validators, error handlers
│   ├── requirements.txt
│   ├── run.py                 # local dev entrypoint / gunicorn target
│   └── .env.example
├── frontend/
│   ├── shared/                # config.js, auth.js, nav.js, auth.css — used by every module
│   ├── auth/                  # login.html, register.html
│   ├── productivity/          # dashboard, goals, planner, tasks, calendar, reminders, study, work
│   ├── wellness/               # nutrition, water, habits, sleep, mood, weight, health, self-care,
│   │                           #   expenses, budgets, income, document vault
│   ├── analytics/              # analytics dashboard (charts, reports, insights, export)
│   ├── settings/               # profile / preferences / password / deactivate account
│   ├── index.html              # entry point — redirects to login or the dashboard
│   └── vercel.json
├── render.yaml
└── README.md
```

---

## How the integration works

The four modules were built independently against slightly different conventions (different import styles, different response-shape helpers, a placeholder `user_id` instead of real auth, etc.). Rather than rewriting each module's business logic, the integration pass:

1. **Unified the backend into one `app/` package.** Wellness's flat `from extensions import db` style and Productivity's `from app.extensions import db` style were both normalized to the same package layout.
2. **Resolved every naming collision without changing behavior.** Auth's `success_response()`/`error_response()` and Wellness's own functions of the *same name* (different argument order) were kept in separate modules (`app/utils/responses.py` vs `app/utils/wellness_responses.py`) instead of being silently merged, which would have broken one side. Same treatment for validators (`validators.py` / `productivity_validators.py` / `wellness_validators.py`).
3. **Wired real authentication in.** Every `user_id` column that was a placeholder `Integer` ("until Auth module is merged") is now a proper `String(36)` foreign key into `users.id`. Every Productivity and Wellness endpoint is scoped to the authenticated user — verified with an automated test that a second account cannot see the first account's data.
4. **Protected every route with JWT**, applied centrally in `app/__init__.py` (one `before_request` hook per blueprint) rather than adding `@jwt_required()` by hand to 130+ individual view functions.
5. **Fixed a real route collision:** the basic infra health-check and the Wellness "Health" vitals tracker both wanted `GET /api/health`. The infra check was renamed to `/api/health-check`.
6. **Rewrote the Analytics module's auth and data layer.** It was originally built against Flask-Login and a Jinja template, and against placeholder model names. It now uses the same JWT pattern as everything else and reads the real merged models (Task, StudySession, MoodEntry, SleepEntry, ExpenseEntry, etc.), and its dashboard page is a static HTML file like the other three modules'.
7. **Added the missing frontend auth flow.** None of the three original frontends had a login/register page or sent an `Authorization` header — they were built assuming auth would be added later. `frontend/auth/`, `frontend/shared/js/auth.js`, and a patch to each module's `api.js` fill that gap; a shared top nav bar (`frontend/shared/js/nav.js`) is auto-injected on every page so people can move between Productivity, Wellness, Analytics, and Settings, and sign out.

## Testing performed

The merged backend was installed into a clean virtual environment and exercised end-to-end with Flask's test client:
register → login → reject request without a token (401) → create a task → list tasks → log a mood entry → dashboard summary aggregation → analytics summary/insights → **confirm a second registered user cannot see the first user's data** → infra health-check → Wellness health-tracker entry. All checks passed, and a full route-conflict scan found zero duplicate `(path, method)` pairs across all 134 registered routes.

Frontend: every HTML file was checked for balanced tags and leftover template syntax; every JavaScript file was syntax-checked with `node --check`.

---

## Running locally

**Backend**
```bash
cd backend
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # edit SECRET_KEY / JWT_SECRET_KEY for anything beyond local testing
python run.py                # http://localhost:5000
```

**Frontend**
```bash
cd frontend
python -m http.server 5500   # or any static file server / the VS Code "Live Server" extension
# open http://localhost:5500
```
The frontend talks to `http://localhost:5000` by default (see `frontend/shared/js/config.js`).

See `DEPLOYMENT.md` for deploying to Vercel + Render.
