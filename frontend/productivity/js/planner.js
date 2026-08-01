/**
 * Planner module — daily time-blocking against /api/planner.
 */

const plannerList = document.getElementById("planner-list");
const entryModal = document.getElementById("entry-modal");
const entryForm = document.getElementById("entry-form");
const datePicker = document.getElementById("plan-date-picker");

let currentEntries = [];
let selectedDate = todayISO();

datePicker.value = selectedDate;

async function loadEntries() {
  const category = document.getElementById("filter-category").value;
  const params = new URLSearchParams({ date: selectedDate });
  if (category) params.set("category", category);

  try {
    currentEntries = await RoutineXAPI.get(`/planner?${params.toString()}`);
    renderEntries(currentEntries);
  } catch (err) {
    toastError(err);
  }
}

function renderEntries(entries) {
  if (!entries.length) {
    plannerList.innerHTML = `<div class="empty-state"><div class="empty-icon">🗓️</div><p>No blocks planned for this day. Add one to shape your schedule.</p></div>`;
    return;
  }

  plannerList.innerHTML = entries
    .map(
      (e) => `
      <div class="entry-row ${e.is_completed ? "completed" : ""}">
        <button class="checkbox-toggle ${e.is_completed ? "checked" : ""}" onclick="toggleEntry(${e.id}, ${!e.is_completed})" aria-label="Toggle complete">✓</button>
        <div class="entry-main">
          <div class="entry-title">${escapeHTML(e.title)}</div>
          <div class="entry-meta">
            <span>${fmtTime(e.start_time)} – ${fmtTime(e.end_time)}</span>
            <span class="badge" style="background:var(--glass); color:var(--text-secondary);">${e.category}</span>
            ${e.notes ? `<span>${escapeHTML(e.notes)}</span>` : ""}
          </div>
        </div>
        <div class="entry-actions">
          <button class="btn btn-ghost btn-sm" onclick="editEntry(${e.id})">Edit</button>
          <button class="btn btn-danger-ghost btn-sm" onclick="removeEntry(${e.id})">Delete</button>
        </div>
      </div>`
    )
    .join("");
}

async function toggleEntry(id, isCompleted) {
  try {
    await RoutineXAPI.patch(`/planner/${id}/complete`, { is_completed: isCompleted });
    loadEntries();
  } catch (err) {
    toastError(err);
  }
}

function openEntryModal(entry = null) {
  entryForm.reset();
  document.getElementById("entry-id").value = entry ? entry.id : "";
  document.getElementById("entry-modal-title").textContent = entry ? "Edit Block" : "New Block";
  document.getElementById("entry-title").value = entry ? entry.title : "";
  document.getElementById("entry-date").value = entry ? entry.plan_date : selectedDate;
  document.getElementById("entry-category").value = entry ? entry.category : "other";
  document.getElementById("entry-start").value = entry ? entry.start_time : nowHHMM();
  document.getElementById("entry-end").value = entry ? entry.end_time : "";
  document.getElementById("entry-notes").value = entry ? entry.notes || "" : "";
  entryModal.classList.add("open");
}

function closeEntryModal() {
  entryModal.classList.remove("open");
}

function editEntry(id) {
  const entry = currentEntries.find((e) => e.id === id);
  if (entry) openEntryModal(entry);
}

async function removeEntry(id) {
  if (!confirm("Delete this planner block?")) return;
  try {
    await RoutineXAPI.del(`/planner/${id}`);
    toast("Block deleted", "success");
    loadEntries();
  } catch (err) {
    toastError(err);
  }
}

document.getElementById("new-entry-btn").addEventListener("click", () => openEntryModal());
document.getElementById("entry-modal-close").addEventListener("click", closeEntryModal);
document.getElementById("entry-cancel-btn").addEventListener("click", closeEntryModal);
entryModal.addEventListener("click", (e) => {
  if (e.target === entryModal) closeEntryModal();
});

entryForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const id = document.getElementById("entry-id").value;
  const startTime = document.getElementById("entry-start").value;
  const endTime = document.getElementById("entry-end").value;
  if (startTime >= endTime) {
    toast("End time must be after start time", "error");
    return;
  }
  const body = {
    title: document.getElementById("entry-title").value.trim(),
    plan_date: document.getElementById("entry-date").value,
    category: document.getElementById("entry-category").value,
    start_time: startTime,
    end_time: endTime,
    notes: document.getElementById("entry-notes").value.trim() || null,
  };

  try {
    if (id) {
      await RoutineXAPI.put(`/planner/${id}`, body);
      toast("Block updated", "success");
    } else {
      await RoutineXAPI.post("/planner", body);
      toast("Block added", "success");
    }
    closeEntryModal();
    if (body.plan_date !== selectedDate) {
      selectedDate = body.plan_date;
      datePicker.value = selectedDate;
    }
    loadEntries();
  } catch (err) {
    toastError(err);
  }
});

function shiftDay(delta) {
  const d = new Date(`${selectedDate}T00:00:00`);
  d.setDate(d.getDate() + delta);
  selectedDate = d.toISOString().slice(0, 10);
  datePicker.value = selectedDate;
  loadEntries();
}

document.getElementById("prev-day-btn").addEventListener("click", () => shiftDay(-1));
document.getElementById("next-day-btn").addEventListener("click", () => shiftDay(1));
document.getElementById("today-btn").addEventListener("click", () => {
  selectedDate = todayISO();
  datePicker.value = selectedDate;
  loadEntries();
});
datePicker.addEventListener("change", () => {
  selectedDate = datePicker.value;
  loadEntries();
});
document.getElementById("filter-category").addEventListener("change", loadEntries);

loadEntries();
