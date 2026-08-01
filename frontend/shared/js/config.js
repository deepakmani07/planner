/**
 * RoutineX — single place to point the whole frontend at a backend.
 *
 * Local development (Flask running via `python run.py`): leave as-is.
 * Production (Vercel frontend -> Render backend): change the URL
 * below to your deployed Render service, e.g.
 *   window.ROUTINEX_API_BASE = "https://routinex-backend.onrender.com";
 *
 * Every module's api.js reads window.ROUTINEX_API_BASE, so this is the
 * only file that needs to change between environments.
 */
window.ROUTINEX_API_BASE = window.ROUTINEX_API_BASE || "http://localhost:5000";
