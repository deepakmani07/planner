/**
 * Self Care Tracker - frontend logic
 * Talks to /api/self-care/* endpoints (see backend/routes/selfcare_routes.py)
 */

const selfcareForm = document.getElementById("selfcareForm");
const entriesList = document.getElementById("entriesList");
const emptyState = document.getElementById("emptyState");

const ACTIVITY_EMOJI = {
  meditation: "🧘", exercise: "🏃", reading: "📖", journaling: "📓",
  therapy: "🗣️", hobby: "🎨", rest: "🛋️", other: "✨",
};

function initDate() {
  document.getElementById("entryDate").value = RX.todayISO();
}

async function loadSummary() {
  try {
    const res = await RX.get(RX.withUserQuery("/api/self-care/summary"));
    document.getElementById("statTotalMinutes").textContent = `${res.data.total_minutes} min`;
    const grid = document.getElementById("byActivityGrid");
    grid.innerHTML = "";
    const entries = Object.entries(res.data.by_activity_minutes);
    if (entries.length === 0) {
      grid.innerHTML = '<div class="rx-empty">No self-care logged yet.</div>';
    } else {
      entries.forEach(([activity, minutes]) => {
        const stat = document.createElement("div");
        stat.className = "rx-stat";
        stat.innerHTML = `<div class="rx-stat-value">${ACTIVITY_EMOJI[activity] || ""} ${minutes} min</div><div class="rx-stat-label">${activity}</div>`;
        grid.appendChild(stat);
      });
    }
  } catch (err) {
    RX.showToast(err.message, "error");
  }
}

async function loadEntries() {
  try {
    const res = await RX.get(RX.withUserQuery("/api/self-care"));
    renderEntries(res.data);
  } catch (err) {
    RX.showToast(err.message, "error");
  }
}

function renderEntries(entries) {
  entriesList.innerHTML = "";
  emptyState.style.display = entries.length ? "none" : "block";
  entries.forEach((e) => {
    const div = document.createElement("div");
    div.className = "rx-list-item";
    div.innerHTML = `
      <div class="rx-list-main">
        <span class="rx-list-title">${ACTIVITY_EMOJI[e.activity_type] || ""} ${RX.escapeHtml(e.activity_type)} · ${e.duration_minutes} min</span>
        <span class="rx-list-meta">${RX.formatDate(e.entry_date)}${e.mood_after ? " · felt " + RX.escapeHtml(e.mood_after) : ""}${e.notes ? " · " + RX.escapeHtml(e.notes) : ""}</span>
      </div>
      <button class="rx-btn rx-btn-danger rx-btn-sm" data-id="${e.id}">Delete</button>
    `;
    div.querySelector("button").addEventListener("click", () => deleteEntry(e.id));
    entriesList.appendChild(div);
  });
}

async function deleteEntry(id) {
  if (!confirm("Delete this self-care entry?")) return;
  try {
    await RX.del(`/api/self-care/${id}?user_id=${RX.getUserId()}`);
    RX.showToast("Entry deleted.", "success");
    refreshAll();
  } catch (err) {
    RX.showToast(err.message, "error");
  }
}

async function refreshAll() {
  await Promise.all([loadSummary(), loadEntries()]);
}

RX.bindForm(selfcareForm, async (formData) => {
  const payload = Object.fromEntries(formData.entries());
  payload.user_id = RX.getUserId();
  if (payload.mood_after === "") delete payload.mood_after;
  await RX.post("/api/self-care", payload);
  RX.showToast("Self-care logged!", "success");
  selfcareForm.reset();
  initDate();
  refreshAll();
});

initDate();
refreshAll();
