(function () {
  "use strict";

  const API_BASE = window.ROUTINEX_API_BASE || "http://localhost:5000";
  const statusEl = document.getElementById("settings-status");

  function setStatus(msg, isError) {
    statusEl.textContent = msg || "";
    statusEl.style.color = isError ? "#fb7185" : "#34d399";
  }

  async function api(path, { method = "GET", body } = {}) {
    const res = await fetch(`${API_BASE}${path}`, {
      method,
      headers: {
        ...(body ? { "Content-Type": "application/json" } : {}),
        ...RXAuth.authHeader(),
      },
      body: body ? JSON.stringify(body) : undefined,
    });
    if (res.status === 401) {
      RXAuth.clearSession();
      window.location.href = RXAuth.LOGIN_PATH;
      return null;
    }
    const json = await res.json().catch(() => null);
    if (!res.ok || !json || json.success === false) {
      const detail = Array.isArray(json && json.errors) ? json.errors.join(" ") : null;
      throw new Error(detail || (json && json.message) || `Request failed (${res.status})`);
    }
    return json.data;
  }

  const profileForm = document.getElementById("profile-form");
  const preferencesForm = document.getElementById("preferences-form");
  const passwordForm = document.getElementById("password-form");

  async function loadProfile() {
    const profile = await api("/api/profile");
    if (!profile) return;
    profileForm.name.value = profile.name || "";
    profileForm.email.value = profile.email || "";
    profileForm.bio.value = profile.bio || "";
    RXAuth.setSession({ user: profile });
  }

  async function loadPreferences() {
    const prefs = await api("/api/preferences");
    if (!prefs) return;
    preferencesForm.theme.value = prefs.theme || "system";
    preferencesForm.language.value = prefs.language || "en";
    preferencesForm.timezone.value = prefs.timezone || "";
    preferencesForm.daily_goal_minutes.value = prefs.daily_goal_minutes ?? 60;
    preferencesForm.notifications_enabled.checked = !!prefs.notifications_enabled;
    preferencesForm.email_notifications.checked = !!prefs.email_notifications;
  }

  profileForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    setStatus("Saving profile…", false);
    try {
      const updated = await api("/api/profile", {
        method: "PUT",
        body: {
          name: profileForm.name.value.trim(),
          email: profileForm.email.value.trim(),
          bio: profileForm.bio.value,
        },
      });
      if (updated) RXAuth.setSession({ user: updated });
      setStatus("Profile saved.", false);
    } catch (err) {
      setStatus(err.message, true);
    }
  });

  preferencesForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    setStatus("Saving preferences…", false);
    try {
      await api("/api/preferences", {
        method: "PUT",
        body: {
          theme: preferencesForm.theme.value,
          language: preferencesForm.language.value,
          timezone: preferencesForm.timezone.value || "UTC",
          daily_goal_minutes: Number(preferencesForm.daily_goal_minutes.value || 60),
          notifications_enabled: preferencesForm.notifications_enabled.checked,
          email_notifications: preferencesForm.email_notifications.checked,
        },
      });
      setStatus("Preferences saved.", false);
    } catch (err) {
      setStatus(err.message, true);
    }
  });

  document.getElementById("reset-preferences-btn").addEventListener("click", async () => {
    setStatus("Resetting preferences…", false);
    try {
      await api("/api/preferences/reset", { method: "POST" });
      await loadPreferences();
      setStatus("Preferences reset to defaults.", false);
    } catch (err) {
      setStatus(err.message, true);
    }
  });

  passwordForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    setStatus("Updating password…", false);
    try {
      await api("/api/profile/change-password", {
        method: "POST",
        body: {
          current_password: passwordForm.current_password.value,
          new_password: passwordForm.new_password.value,
        },
      });
      passwordForm.reset();
      setStatus("Password updated.", false);
    } catch (err) {
      setStatus(err.message, true);
    }
  });

  document.getElementById("deactivate-btn").addEventListener("click", async () => {
    if (!confirm("Deactivate your account? You'll be signed out and won't be able to log back in until it's reactivated.")) return;
    setStatus("Deactivating account…", false);
    try {
      await api("/api/profile", { method: "DELETE" });
      RXAuth.clearSession();
      window.location.href = RXAuth.LOGIN_PATH;
    } catch (err) {
      setStatus(err.message, true);
    }
  });

  Promise.all([loadProfile(), loadPreferences()]).catch((err) => setStatus(err.message, true));
})();
