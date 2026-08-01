/**
 * RoutineX — shared API client for the Productivity Modules.
 * Team Member 2 scope. Every page includes this before its own <module>.js.
 */

const RoutineXAPI = (() => {
  // window.ROUTINEX_API_BASE (set in shared/js/config.js) is the bare
  // backend origin, e.g. "http://localhost:5000" — no "/api" suffix.
  // Every call site in this module (RoutineXAPI.get("/dashboard/summary"),
  // etc.) omits the "/api" prefix too, so it must be appended here,
  // exactly once, regardless of whether ROUTINEX_API_BASE is set.
  const BASE_URL = `${window.ROUTINEX_API_BASE || "http://localhost:5000"}/api`;

  async function request(path, { method = "GET", body } = {}, _isRetry = false) {
    if (window.RXAuth && RXAuth.isSessionEnding()) {
      // Logout (or a prior failed refresh) is already in progress for
      // this page — don't fire yet another request with a token that's
      // about to be/already cleared. The redirect to login is already
      // under way; just stop here quietly.
      return null;
    }

    if (window.RXAuth && !RXAuth.isLoggedIn() && !_isRetry) {
      // No access token at all. requireAuth() at the top of the page
      // already started a redirect to login, but `window.location.href
      // = ...` doesn't halt script execution — the rest of this page's
      // scripts (this one included) keep running until the browser
      // actually finishes navigating. Without this check, that window
      // is enough time to fire a request with no token and log a
      // confusing "Authentication token is missing" error. Stop here
      // instead and let the redirect already in flight take over.
      console.warn(`[RoutineX] Skipping ${path} — not logged in, redirect already in progress.`);
      RXAuth.endSession();
      window.location.href = RXAuth.LOGIN_PATH;
      return null;
    }

    const authHeader = window.RXAuth ? RXAuth.authHeader() : {};

    let res;
    try {
      res = await fetch(`${BASE_URL}${path}`, {
        method,
        headers: {
          ...(body ? { "Content-Type": "application/json" } : {}),
          ...authHeader,
        },
        body: body ? JSON.stringify(body) : undefined,
      });
    } catch (networkErr) {
      throw new Error("Could not reach the RoutineX server. Is the backend running?");
    }

    if (res.status === 401 && window.RXAuth) {
      // Surface exactly why the backend rejected this — "expired",
      // "invalid", "missing", or "revoked" each point to a different
      // root cause, so this is logged before anything else happens.
      const reason = await res.json().catch(() => null);
      console.warn(`[RoutineX] 401 on ${path}:`, reason ? reason.message : "(no JSON body)");

      // Access token missing/expired. Try exactly once to silently
      // refresh it and replay this request before giving up — this is
      // what lets a session survive past the 60-minute access token
      // expiry without forcing a re-login. If we already retried once
      // (or there's no usable refresh token), fall through to logout.
      if (!_isRetry) {
        const newAccessToken = await RXAuth.refreshAccessToken();
        if (newAccessToken && !RXAuth.isSessionEnding()) {
          return request(path, { method, body }, true);
        }
      }
      // Refresh failed too (or already retried, or logout started
      // concurrently) — session is really over. endSession() first so
      // sibling in-flight requests stop themselves instead of firing
      // once more with a cleared token.
      RXAuth.endSession();
      RXAuth.clearSession();
      window.location.href = RXAuth.LOGIN_PATH;
      return null;
    }

    let payload = null;
    try {
      payload = await res.json();
    } catch (_) {
      // no JSON body (e.g. empty 204) — fine
    }

    if (!res.ok || (payload && payload.success === false)) {
      const message = (payload && (payload.error || payload.message)) || `Request failed (${res.status})`;
      throw new Error(message);
    }
    return payload ? payload.data : null;
  }

  const get = (path) => request(path);
  const post = (path, body) => request(path, { method: "POST", body });
  const put = (path, body) => request(path, { method: "PUT", body });
  const patch = (path, body) => request(path, { method: "PATCH", body });
  const del = (path) => request(path, { method: "DELETE" });

  return { get, post, put, patch, del, BASE_URL };
})();

/* ---------------------------------------------------------------------- */
/* Toasts                                                                  */
/* ---------------------------------------------------------------------- */

function toast(message, type = "info") {
  let root = document.getElementById("toast-root");
  if (!root) {
    root = document.createElement("div");
    root.id = "toast-root";
    document.body.appendChild(root);
  }
  const el = document.createElement("div");
  el.className = `toast ${type}`;
  el.textContent = message;
  root.appendChild(el);
  setTimeout(() => el.remove(), 3800);
}

function toastError(err) {
  toast(err && err.message ? err.message : "Something went wrong", "error");
}

/* ---------------------------------------------------------------------- */
/* Formatting helpers shared across module pages                          */
/* ---------------------------------------------------------------------- */

function fmtDate(iso) {
  if (!iso) return "—";
  const d = new Date(`${iso}T00:00:00`);
  return d.toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });
}

function fmtDateShort(iso) {
  if (!iso) return "—";
  const d = new Date(`${iso}T00:00:00`);
  return d.toLocaleDateString(undefined, { month: "short", day: "numeric" });
}

function fmtTime(hhmm) {
  if (!hhmm) return "";
  const [h, m] = hhmm.split(":").map(Number);
  const period = h >= 12 ? "PM" : "AM";
  const hour12 = h % 12 === 0 ? 12 : h % 12;
  return `${hour12}:${String(m).padStart(2, "0")} ${period}`;
}

function fmtDateTime(iso) {
  if (!iso) return "—";
  const d = new Date(iso);
  return d.toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}

function todayISO() {
  const d = new Date();
  return d.toISOString().slice(0, 10);
}

function nowHHMM() {
  const d = new Date();
  return `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
}

function escapeHTML(str) {
  if (str == null) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function debounce(fn, wait = 300) {
  let t;
  return (...args) => {
    clearTimeout(t);
    t = setTimeout(() => fn(...args), wait);
  };
}
