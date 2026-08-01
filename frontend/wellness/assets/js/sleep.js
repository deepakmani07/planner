/**
 * Sleep Tracker - frontend logic
 * Talks to /api/sleep/* endpoints (see backend/routes/sleep_routes.py)
 */

const sleepForm = document.getElementById("sleepForm");
const entriesBody = document.getElementById("entriesBody");
const emptyState = document.getElementById("emptyState");

const QUALITY_LABEL = { poor: "Poor", average: "Average", good: "Good", excellent: "Excellent" };
const QUALITY_BADGE = { poor: "rx-badge-danger", average: "", good: "rx-badge-success", excellent: "rx-badge-success" };

function initDate() {
  document.getElementById("sleepDate").value = RX.todayISO();
}

async function loadSummary() {
  try {
    const res = await RX.get(RX.withUserQuery("/api/sleep/summary"));
    document.getElementById("statAvgDuration").textContent = `${res.data.average_duration_hours}h`;
    document.getElementById("statAvgQuality").textContent = res.data.average_quality_score || "-";
  } catch (err) {
    RX.showToast(err.message, "error");
  }
}

async function loadEntries() {
  try {
    const res = await RX.get(RX.withUserQuery("/api/sleep"));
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
      <td>${RX.formatDate(e.sleep_date)}</td>
      <td>${e.sleep_time}</td>
      <td>${e.wake_time}</td>
      <td>${e.duration_hours}h</td>
      <td><span class="rx-badge ${QUALITY_BADGE[e.quality]}">${QUALITY_LABEL[e.quality]}</span></td>
      <td><button class="rx-btn rx-btn-danger rx-btn-sm" data-id="${e.id}">Delete</button></td>
    `;
    tr.querySelector("button").addEventListener("click", () => deleteEntry(e.id));
    entriesBody.appendChild(tr);
  });
}

async function deleteEntry(id) {
  if (!confirm("Delete this sleep entry?")) return;
  try {
    await RX.del(`/api/sleep/${id}?user_id=${RX.getUserId()}`);
    RX.showToast("Entry deleted.", "success");
    refreshAll();
  } catch (err) {
    RX.showToast(err.message, "error");
  }
}

async function refreshAll() {
  await Promise.all([loadSummary(), loadEntries()]);
}

RX.bindForm(sleepForm, async (formData) => {
  const payload = Object.fromEntries(formData.entries());
  payload.user_id = RX.getUserId();
  await RX.post("/api/sleep", payload);
  RX.showToast("Sleep logged!", "success");
  sleepForm.reset();
  initDate();
  refreshAll();
});

initDate();
refreshAll();
