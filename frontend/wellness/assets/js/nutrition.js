/**
 * Nutrition Tracker - frontend logic
 * Talks to /api/nutrition/* endpoints (see backend/routes/nutrition_routes.py)
 */

const filterDateEl = document.getElementById("filterDate");
const entriesBody = document.getElementById("entriesBody");
const emptyState = document.getElementById("emptyState");
const nutritionForm = document.getElementById("nutritionForm");

const MEAL_LABELS = { breakfast: "Breakfast", lunch: "Lunch", dinner: "Dinner", snack: "Snack" };

function initDates() {
  const today = RX.todayISO();
  filterDateEl.value = today;
  document.getElementById("entryDate").value = today;
}

async function loadSummary() {
  try {
    const res = await RX.get(RX.withUserQuery("/api/nutrition/summary", { date: filterDateEl.value }));
    const s = res.data;
    document.getElementById("statCalories").textContent = Math.round(s.total_calories);
    document.getElementById("statProtein").textContent = `${Math.round(s.total_protein_g)}g`;
    document.getElementById("statCarbs").textContent = `${Math.round(s.total_carbs_g)}g`;
    document.getElementById("statFats").textContent = `${Math.round(s.total_fats_g)}g`;
  } catch (err) {
    RX.showToast(err.message, "error");
  }
}

async function loadEntries() {
  try {
    const res = await RX.get(RX.withUserQuery("/api/nutrition", { date: filterDateEl.value }));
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
      <td>${RX.escapeHtml(e.food_name)}${e.quantity ? ` <span style="color:var(--color-text-muted)">(${RX.escapeHtml(e.quantity)})</span>` : ""}</td>
      <td><span class="rx-badge">${MEAL_LABELS[e.meal_type] || e.meal_type}</span></td>
      <td>${Math.round(e.calories)}</td>
      <td>${Math.round(e.protein_g || 0)}/${Math.round(e.carbs_g || 0)}/${Math.round(e.fats_g || 0)}</td>
      <td>${RX.formatDate(e.entry_date)}</td>
      <td class="rx-row-actions"><button class="rx-btn rx-btn-danger rx-btn-sm" data-id="${e.id}">Delete</button></td>
    `;
    tr.querySelector("button").addEventListener("click", () => deleteEntry(e.id));
    entriesBody.appendChild(tr);
  });
}

async function deleteEntry(id) {
  if (!confirm("Delete this nutrition entry?")) return;
  try {
    await RX.del(`/api/nutrition/${id}?user_id=${RX.getUserId()}`);
    RX.showToast("Entry deleted.", "success");
    refreshAll();
  } catch (err) {
    RX.showToast(err.message, "error");
  }
}

async function refreshAll() {
  await Promise.all([loadSummary(), loadEntries()]);
}

RX.bindForm(nutritionForm, async (formData) => {
  const payload = Object.fromEntries(formData.entries());
  payload.user_id = RX.getUserId();
  ["calories", "protein_g", "carbs_g", "fats_g"].forEach((k) => {
    if (payload[k] === "") delete payload[k];
  });
  await RX.post("/api/nutrition", payload);
  RX.showToast("Meal logged!", "success");
  nutritionForm.reset();
  initDates();
  refreshAll();
});

filterDateEl.addEventListener("change", refreshAll);

initDates();
refreshAll();
