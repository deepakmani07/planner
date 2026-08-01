/**
 * Health Tracker - frontend logic
 * Talks to /api/health/* endpoints (see backend/routes/health_routes.py)
 */

const healthForm = document.getElementById("healthForm");
const entriesBody = document.getElementById("entriesBody");
const emptyState = document.getElementById("emptyState");
const metricTypeEl = document.getElementById("metricType");
const filterMetricEl = document.getElementById("filterMetric");

const METRIC_LABELS = {
  blood_pressure: "Blood Pressure", heart_rate: "Heart Rate", blood_sugar: "Blood Sugar",
  temperature: "Temperature", spo2: "SpO2", other: "Other",
};

function initDate() {
  document.getElementById("entryDate").value = RX.todayISO();
}

function toggleSecondaryField() {
  const isBP = metricTypeEl.value === "blood_pressure";
  document.getElementById("secondaryWrap").style.display = isBP ? "flex" : "none";
  document.getElementById("valueLabel").textContent = isBP ? "Systolic *" : "Value *";
}

async function loadLatest() {
  try {
    const res = await RX.get(RX.withUserQuery("/api/health/latest"));
    const grid = document.getElementById("latestGrid");
    grid.innerHTML = "";
    const entries = Object.values(res.data);
    if (entries.length === 0) {
      grid.innerHTML = '<div class="rx-empty">No readings yet.</div>';
      return;
    }
    entries.forEach((e) => {
      const stat = document.createElement("div");
      stat.className = "rx-stat";
      const valueStr = e.metric_type === "blood_pressure" && e.value_secondary
        ? `${e.value}/${e.value_secondary}` : e.value;
      stat.innerHTML = `<div class="rx-stat-value">${valueStr} ${RX.escapeHtml(e.unit)}</div><div class="rx-stat-label">${METRIC_LABELS[e.metric_type]}</div>`;
      grid.appendChild(stat);
    });
  } catch (err) {
    RX.showToast(err.message, "error");
  }
}

async function loadEntries() {
  try {
    const params = filterMetricEl.value ? { metric_type: filterMetricEl.value } : {};
    const res = await RX.get(RX.withUserQuery("/api/health", params));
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
    const valueStr = e.metric_type === "blood_pressure" && e.value_secondary
      ? `${e.value}/${e.value_secondary}` : e.value;
    tr.innerHTML = `
      <td>${RX.formatDate(e.entry_date)}</td>
      <td><span class="rx-badge">${METRIC_LABELS[e.metric_type] || e.metric_type}</span></td>
      <td>${valueStr}</td>
      <td>${RX.escapeHtml(e.unit)}</td>
      <td><button class="rx-btn rx-btn-danger rx-btn-sm" data-id="${e.id}">Delete</button></td>
    `;
    tr.querySelector("button").addEventListener("click", () => deleteEntry(e.id));
    entriesBody.appendChild(tr);
  });
}

async function deleteEntry(id) {
  if (!confirm("Delete this health entry?")) return;
  try {
    await RX.del(`/api/health/${id}?user_id=${RX.getUserId()}`);
    RX.showToast("Entry deleted.", "success");
    refreshAll();
  } catch (err) {
    RX.showToast(err.message, "error");
  }
}

async function refreshAll() {
  await Promise.all([loadLatest(), loadEntries()]);
}

RX.bindForm(healthForm, async (formData) => {
  const payload = Object.fromEntries(formData.entries());
  payload.user_id = RX.getUserId();
  if (payload.value_secondary === "") delete payload.value_secondary;
  await RX.post("/api/health", payload);
  RX.showToast("Reading logged!", "success");
  healthForm.reset();
  initDate();
  toggleSecondaryField();
  refreshAll();
});

metricTypeEl.addEventListener("change", toggleSecondaryField);
filterMetricEl.addEventListener("change", loadEntries);

initDate();
toggleSecondaryField();
refreshAll();
