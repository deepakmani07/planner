/**
 * Task Manager module — CRUD + status toggling against /api/tasks.
 * Reads /api/goals (read-only) to populate the "linked goal" dropdown.
 */

const tasksList = document.getElementById("tasks-list");
const taskModal = document.getElementById("task-modal");
const taskForm = document.getElementById("task-form");
const goalSelect = document.getElementById("task-goal");

let currentTasks = [];
let goalsCache = [];

async function loadGoalsForSelect() {
  try {
    goalsCache = await RoutineXAPI.get("/goals");
    goalSelect.innerHTML =
      '<option value="">None</option>' +
      goalsCache.map((g) => `<option value="${g.id}">${escapeHTML(g.title)}</option>`).join("");
  } catch (err) {
    // Non-fatal — task creation still works without a linked goal.
  }
}

async function loadTasks() {
  const params = new URLSearchParams();
  const status = document.getElementById("filter-status").value;
  const priority = document.getElementById("filter-priority").value;
  const category = document.getElementById("filter-category").value.trim();
  const dueDate = document.getElementById("filter-due-date").value;
  if (status) params.set("status", status);
  if (priority) params.set("priority", priority);
  if (category) params.set("category", category);
  if (dueDate) params.set("due_date", dueDate);

  try {
    currentTasks = await RoutineXAPI.get(`/tasks?${params.toString()}`);
    renderTasks(currentTasks);
  } catch (err) {
    toastError(err);
  }
}

function goalTitle(goalId) {
  const g = goalsCache.find((x) => x.id === goalId);
  return g ? g.title : null;
}

function renderTasks(tasks) {
  if (!tasks.length) {
    tasksList.innerHTML = `<div class="empty-state"><div class="empty-icon">✅</div><p>No tasks match these filters. Add one to get moving.</p></div>`;
    return;
  }

  const today = todayISO();
  tasksList.innerHTML = tasks
    .map((t) => {
      const isOverdue = t.due_date && t.due_date < today && !["completed", "cancelled"].includes(t.status);
      const linkedGoal = t.goal_id ? goalTitle(t.goal_id) : null;
      return `
      <div class="entry-row ${t.status === "completed" ? "completed" : ""}">
        <button class="checkbox-toggle ${t.status === "completed" ? "checked" : ""}" onclick="quickToggle(${t.id}, '${t.status}')" aria-label="Toggle complete">✓</button>
        <div class="entry-main">
          <div class="entry-title">${escapeHTML(t.title)}</div>
          <div class="entry-meta">
            <span class="badge badge-${t.priority}">${t.priority}</span>
            <span class="badge badge-${isOverdue ? "overdue" : t.status}">${isOverdue ? "overdue" : t.status.replace("_", " ")}</span>
            ${t.due_date ? `<span>📅 ${fmtDateShort(t.due_date)}${t.due_time ? " · " + fmtTime(t.due_time) : ""}</span>` : ""}
            ${t.category ? `<span>${escapeHTML(t.category)}</span>` : ""}
            ${linkedGoal ? `<span>🎯 ${escapeHTML(linkedGoal)}</span>` : ""}
          </div>
        </div>
        <div class="entry-actions">
          <button class="btn btn-ghost btn-sm" onclick="editTask(${t.id})">Edit</button>
          <button class="btn btn-danger-ghost btn-sm" onclick="removeTask(${t.id})">Delete</button>
        </div>
      </div>`;
    })
    .join("");
}

async function quickToggle(id, currentStatus) {
  const nextStatus = currentStatus === "completed" ? "pending" : "completed";
  try {
    await RoutineXAPI.patch(`/tasks/${id}/status`, { status: nextStatus });
    loadTasks();
  } catch (err) {
    toastError(err);
  }
}

function openTaskModal(task = null) {
  taskForm.reset();
  document.getElementById("task-id").value = task ? task.id : "";
  document.getElementById("task-modal-title").textContent = task ? "Edit Task" : "New Task";
  document.getElementById("task-title").value = task ? task.title : "";
  document.getElementById("task-description").value = task ? task.description || "" : "";
  document.getElementById("task-priority").value = task ? task.priority : "medium";
  document.getElementById("task-status").value = task ? task.status : "pending";
  document.getElementById("task-due-date").value = task ? task.due_date || "" : "";
  document.getElementById("task-due-time").value = task ? task.due_time || "" : "";
  document.getElementById("task-category").value = task ? task.category || "" : "";
  goalSelect.value = task && task.goal_id ? task.goal_id : "";
  taskModal.classList.add("open");
}

function closeTaskModal() {
  taskModal.classList.remove("open");
}

function editTask(id) {
  const task = currentTasks.find((t) => t.id === id);
  if (task) openTaskModal(task);
}

async function removeTask(id) {
  if (!confirm("Delete this task?")) return;
  try {
    await RoutineXAPI.del(`/tasks/${id}`);
    toast("Task deleted", "success");
    loadTasks();
  } catch (err) {
    toastError(err);
  }
}

document.getElementById("new-task-btn").addEventListener("click", () => openTaskModal());
document.getElementById("task-modal-close").addEventListener("click", closeTaskModal);
document.getElementById("task-cancel-btn").addEventListener("click", closeTaskModal);
taskModal.addEventListener("click", (e) => {
  if (e.target === taskModal) closeTaskModal();
});

taskForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const id = document.getElementById("task-id").value;
  const body = {
    title: document.getElementById("task-title").value.trim(),
    description: document.getElementById("task-description").value.trim() || null,
    priority: document.getElementById("task-priority").value,
    status: document.getElementById("task-status").value,
    due_date: document.getElementById("task-due-date").value || null,
    due_time: document.getElementById("task-due-time").value || null,
    category: document.getElementById("task-category").value.trim() || null,
    goal_id: goalSelect.value ? Number(goalSelect.value) : null,
  };

  try {
    if (id) {
      await RoutineXAPI.put(`/tasks/${id}`, body);
      toast("Task updated", "success");
    } else {
      await RoutineXAPI.post("/tasks", body);
      toast("Task created", "success");
    }
    closeTaskModal();
    loadTasks();
  } catch (err) {
    toastError(err);
  }
});

["filter-status", "filter-priority", "filter-due-date"].forEach((id) =>
  document.getElementById(id).addEventListener("change", loadTasks)
);
document.getElementById("filter-category").addEventListener("input", debounce(loadTasks, 400));
document.getElementById("clear-filters-btn").addEventListener("click", () => {
  document.getElementById("filter-status").value = "";
  document.getElementById("filter-priority").value = "";
  document.getElementById("filter-category").value = "";
  document.getElementById("filter-due-date").value = "";
  loadTasks();
});

loadGoalsForSelect();
loadTasks();
