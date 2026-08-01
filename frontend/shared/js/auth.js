/**
 * RoutineX — shared auth helper.
 * Used by every frontend module (Productivity, Wellness, Analytics,
 * Settings) so there is exactly one place that knows how tokens are
 * stored and how to attach them to API requests.
 *
 * Include this before any module's own api.js on every protected page:
 *   <script src="../shared/js/auth.js"></script>
 */

const RXAuth = (() => {
  const ACCESS_KEY = "routinex_access_token";
  const REFRESH_KEY = "routinex_refresh_token";
  const USER_KEY = "routinex_user";

  // All module pages live one level under /frontend, so "../auth/login.html"
  // and "../shared/..." resolve correctly from any of them.
  const LOGIN_PATH = "../auth/login.html";

  function getAccessToken() {
    return localStorage.getItem(ACCESS_KEY);
  }

  function getRefreshToken() {
    return localStorage.getItem(REFRESH_KEY);
  }

  function getCurrentUser() {
    try {
      return JSON.parse(localStorage.getItem(USER_KEY) || "null");
    } catch (_) {
      return null;
    }
  }

  function setSession({ access_token, refresh_token, user }) {
    sessionEnding = false;
    if (access_token) localStorage.setItem(ACCESS_KEY, access_token);
    if (refresh_token) localStorage.setItem(REFRESH_KEY, refresh_token);
    if (user) localStorage.setItem(USER_KEY, JSON.stringify(user));
  }

  function clearSession() {
    localStorage.removeItem(ACCESS_KEY);
    localStorage.removeItem(REFRESH_KEY);
    localStorage.removeItem(USER_KEY);
  }

  // Once we've decided the session is over (explicit logout, or a
  // refresh attempt that failed), we stop treating the token as usable
  // even for the brief moment before the browser actually navigates to
  // the login page. Without this, sibling requests still in flight
  // (e.g. Dashboard's 3 parallel calls) can fire one more time against
  // an already-cleared token and surface a confusing "token is missing"
  // error instead of the real "session expired" one.
  let sessionEnding = false;

  function isLoggedIn() {
    return !sessionEnding && !!getAccessToken();
  }

  /** Call at the top of every protected page. Redirects to login if
   * there's no token, and remembers where to return to afterwards. */
  function requireAuth() {
    if (!isLoggedIn()) {
      const returnTo = encodeURIComponent(window.location.pathname + window.location.search);
      window.location.href = `${LOGIN_PATH}?returnTo=${returnTo}`;
    }
  }

  function authHeader() {
    if (sessionEnding) return {};
    const token = getAccessToken();
    return token ? { Authorization: `Bearer ${token}` } : {};
  }

  // If several requests hit a 401 at the same moment (e.g. the
  // Dashboard's Promise.all of 3 calls), they'd otherwise each try to
  // refresh the token independently. This keeps them all pointed at
  // the same in-flight refresh call instead.
  let refreshInFlight = null;

  /**
   * Exchanges the stored refresh token for a new access token via
   * POST /api/auth/refresh (backend requires the *refresh* token in
   * the Authorization header for this one endpoint). Updates the
   * stored access token on success. Returns the new access token, or
   * null if there's no refresh token / the refresh call itself fails
   * (expired or revoked refresh token — the caller should treat that
   * as "must log in again").
   */
  function refreshAccessToken(apiBase) {
    if (refreshInFlight) return refreshInFlight;

    const base = apiBase || window.ROUTINEX_API_BASE || window.RX_API_BASE_URL || "http://localhost:5000";
    const refreshToken = getRefreshToken();
    if (!refreshToken) return Promise.resolve(null);

    refreshInFlight = fetch(`${base}/api/auth/refresh`, {
      method: "POST",
      headers: { Authorization: `Bearer ${refreshToken}` },
    })
      .then(async (res) => {
        if (!res.ok) return null;
        const json = await res.json().catch(() => null);
        const newAccessToken = json && json.data && json.data.access_token;
        if (!newAccessToken) return null;
        localStorage.setItem(ACCESS_KEY, newAccessToken);
        return newAccessToken;
      })
      .catch(() => null)
      .finally(() => {
        refreshInFlight = null;
      });

    return refreshInFlight;
  }

  function isSessionEnding() {
    return sessionEnding;
  }

  /** Marks the session as over immediately (before the async
   * clear/redirect finishes), so any other in-flight request can check
   * this and bail out instead of firing again with a stale/absent token. */
  function endSession() {
    sessionEnding = true;
  }

  async function logout(apiBase) {
    endSession();
    const base = apiBase || window.ROUTINEX_API_BASE || window.RX_API_BASE_URL || "http://localhost:5000";
    try {
      await fetch(`${base}/api/auth/logout`, {
        method: "POST",
        headers: { Authorization: `Bearer ${getAccessToken()}` },
      });
    } catch (_) {
      // best-effort server-side revoke; clear local session regardless
    }
    clearSession();
    window.location.href = LOGIN_PATH;
  }

  return {
    LOGIN_PATH,
    getAccessToken, getRefreshToken, getCurrentUser,
    setSession, clearSession, isLoggedIn, requireAuth, authHeader,
    refreshAccessToken, isSessionEnding, endSession, logout,
  };
})();
