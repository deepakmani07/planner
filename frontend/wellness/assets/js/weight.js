/**
 * Weight Tracker - frontend logic
 * Talks to /api/weight/* endpoints (see backend/routes/weight_routes.py)
 */

const weightForm = document.getElementById("weightForm");
const goalForm = document.getElementById("goalForm");
const entriesBody = document.getElementById("entriesBody");
const emptyState = document.getElementById("emptyState");

function initDate() {
  document.getElementById("entryDate").value = RX.todayISO();
}

async function loadGoal() {
  try {
    const res = await RX.get(RX.withUserQuery("/api/weight/goal"));
    if (res.data) {
      document.getElementById("targetWeight").value = res.data.target_weight_kg;
      document.getElementById("targetDate").value = res.data.target_date || "";
    }
  } catch (err) {
    RX.showToast(err.message, "error");
  }
}

async function loadProgress() {
  try {
    const res = await RX.get(RX.withUserQuery("/api/weight/progress"));
    const d = res.data;
    document.getElementById("statCurrent").textContent = d.current_weight_kg ?? "-";
    document.getElementById("statTarget").textContent = d.target_weight_kg ?? "-";
    document.getElementById("statRemaining").textContent = d.remaining_kg ?? "-";
  } catch (err) {
    RX.showToast(err.message, "error");
  }
}

async function loadEntries() {
  try {
    const res = await RX.get(RX.withUserQuery("/api/weight"));
    renderEntries(res.data);
  } catch (err) {
    RX.showToast(err.message, "error");
  }
}

function renderEntries(entries) {
  entriesBody.innerHTML = "";
  emptyState.style.display = entries.length ? "none" : "block";
  entries.forEach((e) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${RX.formatDate(e.entry_date)}</td>
      <td>${e.weight_kg} kg</td>
      <td>${e.body_fat_pct ?? "-"}</td>
      <td>${e.muscle_mass_kg ?? "-"}</td>
      <td><button class="rx-btn rx-btn-danger rx-btn-sm" data-id="${e.id}">Delete</button></td>
    `;
    tr.querySelector("button").addEventListener("click", () => deleteEntry(e.id));
    entriesBody.appendChild(tr);
  });
}

async function deleteEntry(id) {
  if (!confirm("Delete this weight entry?")) return;
  try {
    await RX.del(`/api/weight/${id}?user_id=${RX.getUserId()}`);
    RX.showToast("Entry deleted.", "success");
    refreshAll();
  } catch (err) {
    RX.showToast(err.message, "error");
  }
}

async function refreshAll() {
  await Promise.all([loadProgress(), loadEntries()]);
}

RX.bindForm(weightForm, async (formData) => {
  const payload = Object.fromEntries(formData.entries());
  payload.user_id = RX.getUserId();
  ["body_fat_pct", "muscle_mass_kg"].forEach((k) => { if (payload[k] === "") delete payload[k]; });
  await RX.post("/api/weight", payload);
  RX.showToast("Weight logged!", "success");
  weightForm.reset();
  initDate();
  refreshAll();
});

RX.bindForm(goalForm, async (formData) => {
  const payload = Object.fromEntries(formData.entries());
  payload.user_id = RX.getUserId();
  if (payload.target_date === "") delete payload.target_date;
  await RX.put("/api/weight/goal", payload);
  RX.showToast("Goal saved!", "success");
  refreshAll();
});

initDate();
loadGoal();
refreshAll();
