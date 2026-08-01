/**
 * Expense Tracker - frontend logic
 * Talks to /api/expenses/* endpoints (see backend/routes/expense_routes.py)
 */

const expenseForm = document.getElementById("expenseForm");
const entriesBody = document.getElementById("entriesBody");
const emptyState = document.getElementById("emptyState");

function initDate() {
  document.getElementById("entryDate").value = RX.todayISO();
}

function fmtCurrency(n) {
  return `₹${Number(n).toLocaleString(undefined, { maximumFractionDigits: 2 })}`;
}

async function loadBreakdown() {
  try {
    const now = new Date();
    const res = await RX.get(RX.withUserQuery("/api/expenses/breakdown", {
      month: now.getMonth() + 1, year: now.getFullYear(),
    }));
    document.getElementById("statTotal").textContent = fmtCurrency(res.data.total);
    const grid = document.getElementById("breakdownGrid");
    grid.innerHTML = "";
    const entries = Object.entries(res.data.by_category);
    if (entries.length === 0) {
      grid.innerHTML = '<div class="rx-empty">No spending logged this month yet.</div>';
    } else {
      entries.forEach(([cat, amount]) => {
        const stat = document.createElement("div");
        stat.className = "rx-stat";
        stat.innerHTML = `<div class="rx-stat-value">${fmtCurrency(amount)}</div><div class="rx-stat-label">${cat}</div>`;
        grid.appendChild(stat);
      });
    }
  } catch (err) {
    RX.showToast(err.message, "error");
  }
}

async function loadEntries() {
  try {
    const res = await RX.get(RX.withUserQuery("/api/expenses"));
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
      <td><span class="rx-badge">${RX.escapeHtml(e.category)}</span></td>
      <td>${fmtCurrency(e.amount)}</td>
      <td>${RX.escapeHtml(e.payment_method || "-")}</td>
      <td>${RX.escapeHtml(e.description || "-")}</td>
      <td><button class="rx-btn rx-btn-danger rx-btn-sm" data-id="${e.id}">Delete</button></td>
    `;
    tr.querySelector("button").addEventListener("click", () => deleteEntry(e.id));
    entriesBody.appendChild(tr);
  });
}

async function deleteEntry(id) {
  if (!confirm("Delete this expense?")) return;
  try {
    await RX.del(`/api/expenses/${id}?user_id=${RX.getUserId()}`);
    RX.showToast("Expense deleted.", "success");
    refreshAll();
  } catch (err) {
    RX.showToast(err.message, "error");
  }
}

async function refreshAll() {
  await Promise.all([loadBreakdown(), loadEntries()]);
}

RX.bindForm(expenseForm, async (formData) => {
  const payload = Object.fromEntries(formData.entries());
  payload.user_id = RX.getUserId();
  await RX.post("/api/expenses", payload);
  RX.showToast("Expense logged!", "success");
  expenseForm.reset();
  initDate();
  refreshAll();
});

initDate();
refreshAll();
