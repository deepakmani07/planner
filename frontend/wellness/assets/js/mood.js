/**
 * Mood Tracker - frontend logic
 * Talks to /api/mood/* endpoints (see backend/routes/mood_routes.py)
 */

const moodForm = document.getElementById("moodForm");
const entriesList = document.getElementById("entriesList");
const emptyState = document.getElementById("emptyState");

const MOOD_EMOJI = {
  happy: "😄", excited: "🤩", calm: "😌", neutral: "😐",
  tired: "😴", anxious: "😟", stressed: "😫", sad: "😢", angry: "😠",
};

function initDate() {
  document.getElementById("entryDate").value = RX.todayISO();
}

async function loadTrends() {
  try {
    const res = await RX.get(RX.withUserQuery("/api/mood/trends"));
    const grid = document.getElementById("moodBreakdown");
    grid.innerHTML = "";
    const breakdown = res.data.mood_breakdown;
    if (Object.keys(breakdown).length === 0) {
      grid.innerHTML = '<div class="rx-empty">Log a mood to see trends here.</div>';
    } else {
      Object.entries(breakdown).forEach(([mood, count]) => {
        const stat = document.createElement("div");
        stat.className = "rx-stat";
        stat.innerHTML = `<div class="rx-stat-value">${MOOD_EMOJI[mood] || ""} ${count}</div><div class="rx-stat-label">${mood}</div>`;
        grid.appendChild(stat);
      });
    }
    document.getElementById("avgIntensity").textContent = res.data.average_intensity || "-";
  } catch (err) {
    RX.showToast(err.message, "error");
  }
}

async function loadEntries() {
  try {
    const res = await RX.get(RX.withUserQuery("/api/mood"));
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
        <span class="rx-list-title">${MOOD_EMOJI[e.mood] || ""} ${RX.escapeHtml(e.mood)} <span class="rx-badge">Intensity ${e.intensity}/5</span></span>
        <span class="rx-list-meta">${RX.formatDate(e.entry_date)}${e.triggers ? " · " + RX.escapeHtml(e.triggers) : ""}${e.notes ? " · " + RX.escapeHtml(e.notes) : ""}</span>
      </div>
      <button class="rx-btn rx-btn-danger rx-btn-sm" data-id="${e.id}">Delete</button>
    `;
    div.querySelector("button").addEventListener("click", () => deleteEntry(e.id));
    entriesList.appendChild(div);
  });
}

async function deleteEntry(id) {
  if (!confirm("Delete this mood entry?")) return;
  try {
    await RX.del(`/api/mood/${id}?user_id=${RX.getUserId()}`);
    RX.showToast("Entry deleted.", "success");
    refreshAll();
  } catch (err) {
    RX.showToast(err.message, "error");
  }
}

async function refreshAll() {
  await Promise.all([loadTrends(), loadEntries()]);
}

RX.bindForm(moodForm, async (formData) => {
  const payload = Object.fromEntries(formData.entries());
  payload.user_id = RX.getUserId();
  await RX.post("/api/mood", payload);
  RX.showToast("Mood logged!", "success");
  moodForm.reset();
  initDate();
  refreshAll();
});

initDate();
refreshAll();
