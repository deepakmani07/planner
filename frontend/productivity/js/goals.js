/**
 * Goals module — CRUD + progress tracking against /api/goals.
 */

const goalsGrid = document.getElementById("goals-grid");
const goalModal = document.getElementById("goal-modal");
const goalForm = document.getElementById("goal-form");

let currentGoals = [];

async function loadGoals() {
  const params = new URLSearchParams();
  const status = document.getElementById("filter-status").value;
  const priority = document.getElementById("filter-priority").value;
  const category = document.getElementById("filter-category").value.trim();
  if (status) params.set("status", status);
  if (priority) params.set("priority", priority);
  if (category) params.set("category", category);

  try {
    currentGoals = await RoutineXAPI.get(`/goals?${params.toString()}`);
    renderGoals(currentGoals);
  } catch (err) {
    toastError(err);
  }
}

function renderGoals(goals) {
  if (!goals.length) {
    goalsGrid.innerHTML = `<div class="glass-card empty-state" style="grid-column:1/-1;"><div class="empty-icon">🎯</div><p>No goals match these filters yet. Set one and start closing the distance.</p></div>`;
    return;
  }

  goalsGrid.innerHTML = goals
    .map(
      (g) => `
      <div class="glass-card">
        <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:10px; margin-bottom:8px;">
          <h3 style="font-size:15.5px;">${escapeHTML(g.title)}</h3>
          <span class="badge badge-${g.priority}">${g.priority}</span>
        </div>
        ${g.description ? `<p style="font-size:12.5px; color:var(--text-secondary); margin-bottom:10px; line-height:1.5;">${escapeHTML(g.description)}</p>` : ""}
        <div style="display:flex; gap:8px; flex-wrap:wrap; margin-bottom:12px;">
          <span class="badge badge-${g.status}">${g.status.replace("_", " ")}</span>
          ${g.category ? `<span class="badge" style="background:var(--glass); color:var(--text-secondary);">${escapeHTML(g.category)}</span>` : ""}
          ${g.target_date ? `<span class="badge" style="background:var(--glass); color:var(--text-secondary);">🎯 ${fmtDateShort(g.target_date)}</span>` : ""}
        </div>
        <div style="display:flex; align-items:center; gap:10px; margin-bottom:14px;">
          <div class="progress-track" style="flex:1;"><div class="progress-fill" style="width:${g.progress}%;"></div></div>
          <span style="font-size:12px; font-weight:600; color:var(--text-secondary);">${g.progress}%</span>
        </div>
        <div style="display:flex; gap:8px;">
          <button class="btn btn-ghost btn-sm" onclick="editGoal(${g.id})">Edit</button>
          <button class="btn btn-danger-ghost btn-sm" onclick="removeGoal(${g.id})">Delete</button>
        </div>
      </div>`
    )
    .join("");
}

function openGoalModal(goal = null) {
  goalForm.reset();
  document.getElementById("goal-id").value = goal ? goal.id : "";
  document.getElementById("goal-modal-title").textContent = goal ? "Edit Goal" : "New Goal";
  document.getElementById("goal-title").value = goal ? goal.title : "";
  document.getElementById("goal-description").value = goal ? goal.description || "" : "";
  document.getElementById("goal-category").value = goal ? goal.category || "" : "";
  document.getElementById("goal-priority").value = goal ? goal.priority : "medium";
  document.getElementById("goal-status").value = goal ? goal.status : "not_started";
  document.getElementById("goal-target-date").value = goal ? goal.target_date || "" : "";
  const progress = goal ? goal.progress : 0;
  document.getElementById("goal-progress").value = progress;
  document.getElementById("goal-progress-value").textContent = progress;
  goalModal.classList.add("open");
}

function closeGoalModal() {
  goalModal.classList.remove("open");
}

function editGoal(id) {
  const goal = currentGoals.find((g) => g.id === id);
  if (goal) openGoalModal(goal);
}

async function removeGoal(id) {
  if (!confirm("Delete this goal? Linked tasks will keep their history but lose the goal reference.")) return;
  try {
    await RoutineXAPI.del(`/goals/${id}`);
    toast("Goal deleted", "success");
    loadGoals();
  } catch (err) {
    toastError(err);
  }
}

document.getElementById("goal-progress").addEventListener("input", (e) => {
  document.getElementById("goal-progress-value").textContent = e.target.value;
});

document.getElementById("new-goal-btn").addEventListener("click", () => openGoalModal());
document.getElementById("goal-modal-close").addEventListener("click", closeGoalModal);
document.getElementById("goal-cancel-btn").addEventListener("click", closeGoalModal);
goalModal.addEventListener("click", (e) => {
  if (e.target === goalModal) closeGoalModal();
});

goalForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const id = document.getElementById("goal-id").value;
  const body = {
    title: document.getElementById("goal-title").value.trim(),
    description: document.getElementById("goal-description").value.trim() || null,
    category: document.getElementById("goal-category").value.trim() || null,
    priority: document.getElementById("goal-priority").value,
    status: document.getElementById("goal-status").value,
    target_date: document.getElementById("goal-target-date").value || null,
    progress: Number(document.getElementById("goal-progress").value),
  };

  try {
    if (id) {
      await RoutineXAPI.put(`/goals/${id}`, body);
      toast("Goal updated", "success");
    } else {
      await RoutineXAPI.post("/goals", body);
      toast("Goal created", "success");
    }
    closeGoalModal();
    loadGoals();
  } catch (err) {
    toastError(err);
  }
});

["filter-status", "filter-priority"].forEach((id) =>
  document.getElementById(id).addEventListener("change", loadGoals)
);
document.getElementById("filter-category").addEventListener("input", debounce(loadGoals, 400));

loadGoals();
