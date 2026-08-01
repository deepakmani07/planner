/**
 * RoutineX - Trackers module - Shared frontend utilities
 * Used by every module: Nutrition, Water, Habit, Sleep, Mood, Weight,
 * Health, Expense, Budget, Income, Self Care, Document Vault.
 *
 * NOTE ON AUTH (post-merge): every request now carries a JWT
 * Authorization header (see apiRequest() below, via shared/js/auth.js),
 * and the backend derives the real user id from that token — it no
 * longer trusts a client-supplied user_id. RX.getUserId()/withUserQuery()
 * are kept as harmless no-ops so none of the existing module scripts
 * that call them needed to change; the ?user_id= they still attach is
 * ignored server-side.
 */

const RX = (() => {
  // Base URL of the Flask backend. Update when wiring to the deployed
  // Render backend, e.g. "https://routinex-backend.onrender.com"
  const API_BASE_URL = window.ROUTINEX_API_BASE || window.RX_API_BASE_URL || "http://localhost:5000";

  function getUserId() {
    return localStorage.getItem("rx_user_id") || "1";
  }

  async function apiRequest(path, { method = "GET", body = null, isFormData = false } = {}) {
    const url = `${API_BASE_URL}${path}`;
    const options = { method, headers: { ...(window.RXAuth ? RXAuth.authHeader() : {}) } };

    if (isFormData) {
      options.body = body;
    } else if (body !== null) {
      options.headers["Content-Type"] = "application/json";
      options.body = JSON.stringify(body);
    }

    let response, json;
    try {
      response = await fetch(url, options);
    } catch (networkErr) {
      throw new Error("Could not reach the server. Check your connection and try again.");
    }

    if (response.status === 401 && window.RXAuth) {
      RXAuth.clearSession();
      window.location.href = RXAuth.LOGIN_PATH;
      throw new Error("Session expired. Redirecting to sign in...");
    }

    try {
      json = await response.json();
    } catch (parseErr) {
      throw new Error("Unexpected server response.");
    }

    if (!response.ok || json.success === false) {
      throw new Error(json.error || json.message || `Request failed (${response.status})`);
    }
    return json;
  }

  function get(path) {
    return apiRequest(path, { method: "GET" });
  }
  function post(path, body) {
    return apiRequest(path, { method: "POST", body });
  }
  function put(path, body) {
    return apiRequest(path, { method: "PUT", body });
  }
  function del(path) {
    return apiRequest(path, { method: "DELETE" });
  }
  function postForm(path, formData) {
    return apiRequest(path, { method: "POST", body: formData, isFormData: true });
  }
  function withUserQuery(path, params = {}) {
    const usp = new URLSearchParams({ user_id: getUserId(), ...params });
    // strip empty values so we don't send e.g. start_date=
    Array.from(usp.keys()).forEach((k) => { if (usp.get(k) === "" || usp.get(k) == null) usp.delete(k); });
    return `${path}?${usp.toString()}`;
  }

  function showToast(message, type = "default") {
    let toast = document.getElementById("rx-toast");
    if (!toast) {
      toast = document.createElement("div");
      toast.id = "rx-toast";
      toast.className = "rx-toast";
      document.body.appendChild(toast);
    }
    toast.textContent = message;
    toast.className = "rx-toast rx-show" + (type === "error" ? " rx-toast-error" : type === "success" ? " rx-toast-success" : "");
    clearTimeout(toast._timeout);
    toast._timeout = setTimeout(() => toast.classList.remove("rx-show"), 3000);
  }

  function todayISO() {
    return new Date().toISOString().slice(0, 10);
  }

  function escapeHtml(str) {
    if (str === null || str === undefined) return "";
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function formatDate(isoDate) {
    if (!isoDate) return "-";
    const d = new Date(isoDate + (isoDate.length === 10 ? "T00:00:00" : ""));
    return d.toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" });
  }

  /** Attaches a submit handler that clears prior field errors, calls
   *  onSubmit(payload), and renders any ValidationError message from
   *  the API next to the relevant field (falls back to a toast). */
  function bindForm(formEl, onSubmit) {
    formEl.addEventListener("submit", async (e) => {
      e.preventDefault();
      formEl.querySelectorAll(".rx-error").forEach((el) => (el.textContent = ""));
      const submitBtn = formEl.querySelector('button[type="submit"]');
      if (submitBtn) submitBtn.disabled = true;
      try {
        await onSubmit(new FormData(formEl));
      } catch (err) {
        showToast(err.message || "Something went wrong.", "error");
      } finally {
        if (submitBtn) submitBtn.disabled = false;
      }
    });
  }

  return {
    API_BASE_URL, getUserId, get, post, put, del, postForm,
    withUserQuery, showToast, todayISO, escapeHtml, formatDate, bindForm,
  };
})();
