/**
 * Work Tracker module — CRUD + status toggling + aggregated stats
 * against /api/work.
 */

const workLogsList = document.getElementById("work-logs-list");
const logModal = document.getElementById("log-modal");
const logForm = document.getElementById("log-form");

let currentLogs = [];

async function loadWorkStats() {
  try {
    const stats = await RoutineXAPI.get("/work/stats?days=7");
    renderWorkStats(stats);
  } catch (err) {
    toastError(err);
  }
}

function renderWorkStats(s) {
  const topProject = Object.entries(s.hours_by_project).sort((a, b) => b[1] - a[1])[0];
  const cards = [
    { label: "Total hours (7d)", value: `${s.total_hours}h`, sub: `${s.entry_count} entries` },
    { label: "In progress", value: s.status_counts.in_progress || 0, sub: "active items" },
    { label: "Blocked", value: s.status_counts.blocked || 0, sub: "need attention", cls: (s.status_counts.blocked || 0) > 0 ? "down" : "up" },
    { label: "Top project", value: topProject ? topProject[0] : "—", sub: topProject ? `${topProject[1]}h logged` : "no data yet" },
  ];
  document.getElementById("work-stat-cards").innerHTML = cards
    .map(
      (c) => `
      <div class="glass-card stat-card">
        <span class="stat-label">${c.label}</span>
        <span class="stat-value">${c.value}</span>
        <span class="stat-sub ${c.cls || ""}">${c.sub}</span>
      </div>`
    )
    .join("");
}

async function loadWorkLogs() {
  const params = new URLSearchParams();
  const project = document.getElementById("filter-project").value.trim();
  const status = document.getElementById("filter-status").value;
  const category = document.getElementById("filter-category").value;
  if (project) params.set("project_name", project);
  if (status) params.set("status", status);
  if (category) params.set("category", category);

  try {
    currentLogs = await RoutineXAPI.get(`/work?${params.toString()}`);
    renderWorkLogs(currentLogs);
  } catch (err) {
    toastError(err);
  }
}

function renderWorkLogs(logs) {
  if (!logs.length) {
    workLogsList.innerHTML = `<div class="empty-state"><div class="empty-icon">💼</div><p>No work logged yet. Add your first entry above.</p></div>`;
    return;
  }
  workLogsList.innerHTML = logs
    .map(
      (w) => `
      <div class="entry-row ${w.status === "completed" ? "completed" : ""}">
        <div class="entry-main">
          <div class="entry-title">${escapeHTML(w.project_name)}</div>
          <div class="entry-meta">
            <span class="badge badge-${w.priority}">${w.priority}</span>
            <span class="badge badge-${w.status}">${w.status.replace("_", " ")}</span>
            <span class="badge" style="background:var(--glass); color:var(--text-secondary);">${w.category}</span>
            <span>📅 ${fmtDateShort(w.work_date)}</span>
            <span>⏱ ${w.hours_spent}h</span>
            ${w.task_description ? `<span>${escapeHTML(w.task_description)}</span>` : ""}
          </div>
        </div>
        <div class="entry-actions">
          <button class="btn btn-ghost btn-sm" onclick="editLog(${w.id})">Edit</button>
          <button class="btn btn-danger-ghost btn-sm" onclick="removeLog(${w.id})">Delete</button>
        </div>
      </div>`
    )
    .join("");
}

function openLogModal(log = null) {
  logForm.reset();
  document.getElementById("log-id").value = log ? log.id : "";
  document.getElementById("log-modal-title").textContent = log ? "Edit Work Log" : "Log Work";
  document.getElementById("log-project").value = log ? log.project_name : "";
  document.getElementById("log-description").value = log ? log.task_description || "" : "";
  document.getElementById("log-category").value = log ? log.category : "other";
  document.getElementById("log-priority").value = log ? log.priority : "medium";
  document.getElementById("log-status").value = log ? log.status : "pending";
  document.getElementById("log-date").value = log ? log.work_date : todayISO();
  document.getElementById("log-hours").value = log ? log.hours_spent : 1;
  logModal.classList.add("open");
}

function closeLogModal() {
  logModal.classList.remove("open");
}

function editLog(id) {
  const log = currentLogs.find((w) => w.id === id);
  if (log) openLogModal(log);
}

async function removeLog(id) {
  if (!confirm("Delete this work log?")) return;
  try {
    await RoutineXAPI.del(`/work/${id}`);
    toast("Work log deleted", "success");
    loadWorkLogs();
    loadWorkStats();
  } catch (err) {
    toastError(err);
  }
}

document.getElementById("new-log-btn").addEventListener("click", () => openLogModal());
document.getElementById("log-modal-close").addEventListener("click", closeLogModal);
document.getElementById("log-cancel-btn").addEventListener("click", closeLogModal);
logModal.addEventListener("click", (e) => {
  if (e.target === logModal) closeLogModal();
});

logForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const id = document.getElementById("log-id").value;
  const body = {
    project_name: document.getElementById("log-project").value.trim(),
    task_description: document.getElementById("log-description").value.trim() || null,
    category: document.getElementById("log-category").value,
    priority: document.getElementById("log-priority").value,
    status: document.getElementById("log-status").value,
    work_date: document.getElementById("log-date").value,
    hours_spent: Number(document.getElementById("log-hours").value) || 0,
  };

  try {
    if (id) {
      await RoutineXAPI.put(`/work/${id}`, body);
      toast("Work log updated", "success");
    } else {
      await RoutineXAPI.post("/work", body);
      toast("Work logged", "success");
    }
    closeLogModal();
    loadWorkLogs();
    loadWorkStats();
  } catch (err) {
    toastError(err);
  }
});

["filter-status", "filter-category"].forEach((id) =>
  document.getElementById(id).addEventListener("change", loadWorkLogs)
);
document.getElementById("filter-project").addEventListener("input", debounce(loadWorkLogs, 400));

loadWorkStats();
loadWorkLogs();
