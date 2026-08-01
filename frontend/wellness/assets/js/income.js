/**
 * Income Tracker - frontend logic
 * Talks to /api/income/* endpoints (see backend/routes/income_routes.py)
 */

const incomeForm = document.getElementById("incomeForm");
const entriesBody = document.getElementById("entriesBody");
const emptyState = document.getElementById("emptyState");

function initDate() {
  document.getElementById("entryDate").value = RX.todayISO();
}

function fmtCurrency(n) {
  return `₹${Number(n).toLocaleString(undefined, { maximumFractionDigits: 2 })}`;
}

async function loadSummary() {
  try {
    const now = new Date();
    const res = await RX.get(RX.withUserQuery("/api/income/summary", {
      month: now.getMonth() + 1, year: now.getFullYear(),
    }));
    document.getElementById("statTotal").textContent = fmtCurrency(res.data.total);
    const grid = document.getElementById("bySourceGrid");
    grid.innerHTML = "";
    const entries = Object.entries(res.data.by_source);
    if (entries.length === 0) {
      grid.innerHTML = '<div class="rx-empty">No income logged this month yet.</div>';
    } else {
      entries.forEach(([src, amount]) => {
        const stat = document.createElement("div");
        stat.className = "rx-stat";
        stat.innerHTML = `<div class="rx-stat-value">${fmtCurrency(amount)}</div><div class="rx-stat-label">${RX.escapeHtml(src)}</div>`;
        grid.appendChild(stat);
      });
    }
  } catch (err) {
    RX.showToast(err.message, "error");
  }
}

async function loadEntries() {
  try {
    const res = await RX.get(RX.withUserQuery("/api/income"));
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
      <td>${RX.escapeHtml(e.source)}</td>
      <td><span class="rx-badge">${RX.escapeHtml(e.category)}</span></td>
      <td>${fmtCurrency(e.amount)}</td>
      <td>${e.is_recurring ? "Yes" : "No"}</td>
      <td><button class="rx-btn rx-btn-danger rx-btn-sm" data-id="${e.id}">Delete</button></td>
    `;
    tr.querySelector("button").addEventListener("click", () => deleteEntry(e.id));
    entriesBody.appendChild(tr);
  });
}

async function deleteEntry(id) {
  if (!confirm("Delete this income entry?")) return;
  try {
    await RX.del(`/api/income/${id}?user_id=${RX.getUserId()}`);
    RX.showToast("Entry deleted.", "success");
    refreshAll();
  } catch (err) {
    RX.showToast(err.message, "error");
  }
}

async function refreshAll() {
  await Promise.all([loadSummary(), loadEntries()]);
}

RX.bindForm(incomeForm, async (formData) => {
  const payload = Object.fromEntries(formData.entries());
  payload.user_id = RX.getUserId();
  payload.is_recurring = payload.is_recurring === "true";
  await RX.post("/api/income", payload);
  RX.showToast("Income logged!", "success");
  incomeForm.reset();
  initDate();
  refreshAll();
});

initDate();
refreshAll();
