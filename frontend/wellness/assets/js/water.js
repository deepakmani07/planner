/**
 * Water Tracker - frontend logic
 * Talks to /api/water/* endpoints (see backend/routes/water_routes.py)
 */

const filterDateEl = document.getElementById("filterDate");
const entriesList = document.getElementById("entriesList");
const emptyState = document.getElementById("emptyState");
const waterForm = document.getElementById("waterForm");
const goalForm = document.getElementById("goalForm");

function initDates() {
  const today = RX.todayISO();
  filterDateEl.value = today;
  document.getElementById("entryDate").value = today;
}

async function loadGoal() {
  try {
    const res = await RX.get(RX.withUserQuery("/api/water/goal"));
    document.getElementById("dailyGoal").value = res.data.daily_goal_ml;
  } catch (err) {
    RX.showToast(err.message, "error");
  }
}

async function loadSummary() {
  try {
    const res = await RX.get(RX.withUserQuery("/api/water/summary", { date: filterDateEl.value }));
    const s = res.data;
    document.getElementById("statTotal").textContent = `${Math.round(s.total_ml)} ml`;
    document.getElementById("statGoal").textContent = `${Math.round(s.goal_ml)} ml`;
    document.getElementById("statPct").textContent = `${s.progress_pct}%`;
    document.getElementById("progressBar").style.width = `${Math.min(s.progress_pct, 100)}%`;
  } catch (err) {
    RX.showToast(err.message, "error");
  }
}

async function loadEntries() {
  try {
    const res = await RX.get(RX.withUserQuery("/api/water", { date: filterDateEl.value }));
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
        <span class="rx-list-title">${Math.round(e.amount_ml)} ml</span>
        <span class="rx-list-meta">${RX.formatDate(e.entry_date)}</span>
      </div>
      <button class="rx-btn rx-btn-danger rx-btn-sm" data-id="${e.id}">Delete</button>
    `;
    div.querySelector("button").addEventListener("click", () => deleteEntry(e.id));
    entriesList.appendChild(div);
  });
}

async function deleteEntry(id) {
  if (!confirm("Delete this water entry?")) return;
  try {
    await RX.del(`/api/water/${id}?user_id=${RX.getUserId()}`);
    RX.showToast("Entry deleted.", "success");
    refreshAll();
  } catch (err) {
    RX.showToast(err.message, "error");
  }
}

async function logAmount(amountMl) {
  try {
    await RX.post("/api/water", {
      amount_ml: amountMl,
      entry_date: filterDateEl.value,
      user_id: RX.getUserId(),
    });
    RX.showToast(`Logged ${amountMl} ml.`, "success");
    refreshAll();
  } catch (err) {
    RX.showToast(err.message, "error");
  }
}

async function refreshAll() {
  await Promise.all([loadSummary(), loadEntries()]);
}

RX.bindForm(waterForm, async (formData) => {
  const payload = Object.fromEntries(formData.entries());
  payload.user_id = RX.getUserId();
  await RX.post("/api/water", payload);
  RX.showToast("Water logged!", "success");
  waterForm.reset();
  initDates();
  refreshAll();
});

RX.bindForm(goalForm, async (formData) => {
  const payload = Object.fromEntries(formData.entries());
  payload.user_id = RX.getUserId();
  await RX.put("/api/water/goal", payload);
  RX.showToast("Goal updated!", "success");
  refreshAll();
});

document.querySelectorAll("button[data-ml]").forEach((btn) => {
  btn.addEventListener("click", () => logAmount(Number(btn.dataset.ml)));
});

filterDateEl.addEventListener("change", refreshAll);

initDates();
loadGoal();
refreshAll();
