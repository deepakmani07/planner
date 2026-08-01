/**
 * Habit Tracker - frontend logic
 * Talks to /api/habits/* endpoints (see backend/routes/habit_routes.py)
 */

const habitForm = document.getElementById("habitForm");
const habitsList = document.getElementById("habitsList");
const emptyState = document.getElementById("emptyState");

async function loadHabits() {
  try {
    const res = await RX.get(RX.withUserQuery("/api/habits"));
    renderHabits(res.data);
  } catch (err) {
    RX.showToast(err.message, "error");
  }
}

function renderHabits(habits) {
  habitsList.innerHTML = "";
  emptyState.style.display = habits.length ? "none" : "block";
  const today = RX.todayISO();

  habits.forEach((h) => {
    const div = document.createElement("div");
    div.className = "rx-list-item";
    div.innerHTML = `
      <div class="rx-list-main">
        <span class="rx-list-title">${RX.escapeHtml(h.name)}</span>
        <span class="rx-list-meta">
          ${h.frequency === "daily" ? "Daily" : "Weekly"} ·
          🔥 ${h.current_streak} day streak (best: ${h.longest_streak})
          ${h.description ? " · " + RX.escapeHtml(h.description) : ""}
        </span>
      </div>
      <div class="rx-row-actions">
        <button class="rx-btn rx-btn-primary rx-btn-sm" data-action="checkin" data-id="${h.id}">Check in today</button>
        <button class="rx-btn rx-btn-secondary rx-btn-sm" data-action="undo" data-id="${h.id}">Undo</button>
        <button class="rx-btn rx-btn-danger rx-btn-sm" data-action="delete" data-id="${h.id}">Delete</button>
      </div>
    `;
    div.querySelector('[data-action="checkin"]').addEventListener("click", () => checkin(h.id));
    div.querySelector('[data-action="undo"]').addEventListener("click", () => undoCheckin(h.id));
    div.querySelector('[data-action="delete"]').addEventListener("click", () => deleteHabit(h.id));
    habitsList.appendChild(div);
  });
}

async function checkin(id) {
  try {
    await RX.post(`/api/habits/${id}/checkin`, { log_date: RX.todayISO() });
    RX.showToast("Nice! Checked in.", "success");
    loadHabits();
  } catch (err) {
    RX.showToast(err.message, "error");
  }
}

async function undoCheckin(id) {
  try {
    await RX.del(`/api/habits/${id}/checkin?log_date=${RX.todayISO()}`);
    RX.showToast("Check-in undone.", "success");
    loadHabits();
  } catch (err) {
    RX.showToast(err.message, "error");
  }
}

async function deleteHabit(id) {
  if (!confirm("Delete this habit and all its history?")) return;
  try {
    await RX.del(`/api/habits/${id}?user_id=${RX.getUserId()}`);
    RX.showToast("Habit deleted.", "success");
    loadHabits();
  } catch (err) {
    RX.showToast(err.message, "error");
  }
}

RX.bindForm(habitForm, async (formData) => {
  const payload = Object.fromEntries(formData.entries());
  payload.user_id = RX.getUserId();
  await RX.post("/api/habits", payload);
  RX.showToast("Habit created!", "success");
  habitForm.reset();
  loadHabits();
});

loadHabits();
