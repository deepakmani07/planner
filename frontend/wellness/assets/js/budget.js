/**
 * Budget Tracker - frontend logic
 * Talks to /api/budgets/* endpoints (see backend/routes/budget_routes.py)
 */

const budgetForm = document.getElementById("budgetForm");
const entriesBody = document.getElementById("entriesBody");
const emptyState = document.getElementById("emptyState");
const statusList = document.getElementById("statusList");
const emptyStatus = document.getElementById("emptyStatus");

function fmtCurrency(n) {
  return `₹${Number(n).toLocaleString(undefined, { maximumFractionDigits: 2 })}`;
}

function initMonthYear() {
  const now = new Date();
  document.getElementById("month").value = now.getMonth() + 1;
  document.getElementById("year").value = now.getFullYear();
}

async function loadStatus() {
  try {
    const now = new Date();
    const res = await RX.get(RX.withUserQuery("/api/budgets/status", {
      month: now.getMonth() + 1, year: now.getFullYear(),
    }));
    statusList.innerHTML = "";
    emptyStatus.style.display = res.data.length ? "none" : "block";
    res.data.forEach((b) => {
      const div = document.createElement("div");
      div.className = "rx-list-item";
      const badgeClass = b.is_over_budget ? "rx-badge-danger" : b.percent_used > 80 ? "rx-badge-warning" : "rx-badge-success";
      div.innerHTML = `
        <div class="rx-list-main" style="flex:1;">
          <span class="rx-list-title">${RX.escapeHtml(b.category)} <span class="rx-badge ${badgeClass}">${b.percent_used}%</span></span>
          <span class="rx-list-meta">${fmtCurrency(b.spent)} spent of ${fmtCurrency(b.monthly_limit)} · ${fmtCurrency(b.remaining)} remaining</span>
          <div class="rx-progress" style="margin-top:6px;"><div class="rx-progress-bar" style="width:${Math.min(b.percent_used, 100)}%; background:${b.is_over_budget ? "var(--color-danger)" : "var(--color-primary)"}"></div></div>
        </div>
      `;
      statusList.appendChild(div);
    });
  } catch (err) {
    RX.showToast(err.message, "error");
  }
}

async function loadEntries() {
  try {
    const res = await RX.get(RX.withUserQuery("/api/budgets"));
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
      <td><span class="rx-badge">${RX.escapeHtml(e.category)}</span></td>
      <td>${fmtCurrency(e.monthly_limit)}</td>
      <td>${e.month}/${e.year}</td>
      <td><button class="rx-btn rx-btn-danger rx-btn-sm" data-id="${e.id}">Delete</button></td>
    `;
    tr.querySelector("button").addEventListener("click", () => deleteEntry(e.id));
    entriesBody.appendChild(tr);
  });
}

async function deleteEntry(id) {
  if (!confirm("Delete this budget?")) return;
  try {
    await RX.del(`/api/budgets/${id}?user_id=${RX.getUserId()}`);
    RX.showToast("Budget deleted.", "success");
    refreshAll();
  } catch (err) {
    RX.showToast(err.message, "error");
  }
}

async function refreshAll() {
  await Promise.all([loadStatus(), loadEntries()]);
}

RX.bindForm(budgetForm, async (formData) => {
  const payload = Object.fromEntries(formData.entries());
  payload.user_id = RX.getUserId();
  await RX.post("/api/budgets", payload);
  RX.showToast("Budget set!", "success");
  const cat = budgetForm.category.value;
  budgetForm.reset();
  initMonthYear();
  budgetForm.category.value = cat;
  refreshAll();
});

initMonthYear();
refreshAll();
