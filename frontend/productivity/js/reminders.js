/**
 * Reminder System module — CRUD + snooze/dismiss against /api/reminders.
 */

const remindersList = document.getElementById("reminders-list");
const reminderModal = document.getElementById("reminder-modal");
const reminderForm = document.getElementById("reminder-form");

let currentReminders = [];

async function loadReminders() {
  const params = new URLSearchParams();
  const isActive = document.getElementById("filter-active").value;
  const relatedModule = document.getElementById("filter-module").value;
  if (isActive) params.set("is_active", isActive);
  if (relatedModule) params.set("related_module", relatedModule);

  try {
    currentReminders = await RoutineXAPI.get(`/reminders?${params.toString()}`);
    renderReminders(currentReminders);
  } catch (err) {
    toastError(err);
  }
}

function renderReminders(reminders) {
  if (!reminders.length) {
    remindersList.innerHTML = `<div class="empty-state"><div class="empty-icon">🔔</div><p>No reminders here. Set one so nothing gets missed.</p></div>`;
    return;
  }

  const now = new Date();
  remindersList.innerHTML = reminders
    .map((r) => {
      const isOverdue = r.is_active && new Date(r.remind_at) < now;
      return `
      <div class="entry-row ${!r.is_active ? "completed" : ""}">
        <div class="entry-main">
          <div class="entry-title">${escapeHTML(r.title)}</div>
          <div class="entry-meta">
            <span class="badge ${isOverdue ? "badge-overdue" : "badge-in_progress"}">${isOverdue ? "overdue" : "scheduled"}</span>
            <span>🕐 ${fmtDateTime(r.remind_at)}</span>
            ${r.repeat !== "none" ? `<span class="badge" style="background:var(--glass); color:var(--text-secondary);">repeats ${r.repeat}</span>` : ""}
            ${r.related_module ? `<span>${r.related_module}</span>` : ""}
            ${!r.is_active ? "<span>dismissed</span>" : ""}
          </div>
        </div>
        <div class="entry-actions">
          ${r.is_active ? `<button class="btn btn-ghost btn-sm" onclick="snoozeReminder(${r.id})">Snooze 15m</button>` : ""}
          ${r.is_active ? `<button class="btn btn-ghost btn-sm" onclick="dismissReminder(${r.id})">Dismiss</button>` : ""}
          <button class="btn btn-ghost btn-sm" onclick="editReminder(${r.id})">Edit</button>
          <button class="btn btn-danger-ghost btn-sm" onclick="removeReminder(${r.id})">Delete</button>
        </div>
      </div>`;
    })
    .join("");
}

async function snoozeReminder(id) {
  try {
    await RoutineXAPI.patch(`/reminders/${id}/snooze`, { minutes: 15 });
    toast("Snoozed by 15 minutes", "success");
    loadReminders();
  } catch (err) {
    toastError(err);
  }
}

async function dismissReminder(id) {
  try {
    await RoutineXAPI.patch(`/reminders/${id}/dismiss`, {});
    toast("Reminder dismissed", "success");
    loadReminders();
  } catch (err) {
    toastError(err);
  }
}

function openReminderModal(reminder = null) {
  reminderForm.reset();
  document.getElementById("reminder-id").value = reminder ? reminder.id : "";
  document.getElementById("reminder-modal-title").textContent = reminder ? "Edit Reminder" : "New Reminder";
  document.getElementById("reminder-title").value = reminder ? reminder.title : "";
  document.getElementById("reminder-message").value = reminder ? reminder.message || "" : "";
  document.getElementById("reminder-remind-at").value = reminder
    ? reminder.remind_at.slice(0, 16)
    : "";
  document.getElementById("reminder-repeat").value = reminder ? reminder.repeat : "none";
  document.getElementById("reminder-related-module").value = reminder ? reminder.related_module || "" : "";
  reminderModal.classList.add("open");
}

function closeReminderModal() {
  reminderModal.classList.remove("open");
}

function editReminder(id) {
  const reminder = currentReminders.find((r) => r.id === id);
  if (reminder) openReminderModal(reminder);
}

async function removeReminder(id) {
  if (!confirm("Delete this reminder?")) return;
  try {
    await RoutineXAPI.del(`/reminders/${id}`);
    toast("Reminder deleted", "success");
    loadReminders();
  } catch (err) {
    toastError(err);
  }
}

document.getElementById("new-reminder-btn").addEventListener("click", () => openReminderModal());
document.getElementById("reminder-modal-close").addEventListener("click", closeReminderModal);
document.getElementById("reminder-cancel-btn").addEventListener("click", closeReminderModal);
reminderModal.addEventListener("click", (e) => {
  if (e.target === reminderModal) closeReminderModal();
});

reminderForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const id = document.getElementById("reminder-id").value;
  const body = {
    title: document.getElementById("reminder-title").value.trim(),
    message: document.getElementById("reminder-message").value.trim() || null,
    remind_at: document.getElementById("reminder-remind-at").value,
    repeat: document.getElementById("reminder-repeat").value,
    related_module: document.getElementById("reminder-related-module").value || null,
  };

  try {
    if (id) {
      await RoutineXAPI.put(`/reminders/${id}`, body);
      toast("Reminder updated", "success");
    } else {
      await RoutineXAPI.post("/reminders", body);
      toast("Reminder created", "success");
    }
    closeReminderModal();
    loadReminders();
  } catch (err) {
    toastError(err);
  }
});

["filter-active", "filter-module"].forEach((id) =>
  document.getElementById(id).addEventListener("change", loadReminders)
);

loadReminders();
