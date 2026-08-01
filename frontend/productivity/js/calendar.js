/**
 * Calendar module — month grid view against /api/calendar.
 */

const calGrid = document.getElementById("cal-grid");
const calDowRow = document.getElementById("cal-dow-row");
const eventModal = document.getElementById("event-modal");
const eventForm = document.getElementById("event-form");

const DOW = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
calDowRow.innerHTML = DOW.map((d) => `<div class="cal-dow">${d}</div>`).join("");

const today = new Date();
let viewYear = today.getFullYear();
let viewMonth = today.getMonth() + 1; // 1-indexed to match the API
let selectedDate = todayISO();
let monthEvents = [];

async function loadMonth() {
  try {
    monthEvents = await RoutineXAPI.get(`/calendar?month=${viewMonth}&year=${viewYear}`);
    renderMonthLabel();
    renderGrid();
    renderDayPanel();
  } catch (err) {
    toastError(err);
  }
}

function renderMonthLabel() {
  const label = new Date(viewYear, viewMonth - 1, 1).toLocaleDateString(undefined, {
    month: "long",
    year: "numeric",
  });
  document.getElementById("cal-month-label").textContent = label;
}

function eventsOn(dateStr) {
  return monthEvents.filter((e) => e.event_date === dateStr);
}

function renderGrid() {
  const firstOfMonth = new Date(viewYear, viewMonth - 1, 1);
  const startWeekday = firstOfMonth.getDay();
  const daysInMonth = new Date(viewYear, viewMonth, 0).getDate();
  const daysInPrevMonth = new Date(viewYear, viewMonth - 1, 0).getDate();

  const cells = [];
  for (let i = startWeekday - 1; i >= 0; i--) {
    cells.push({ day: daysInPrevMonth - i, otherMonth: true });
  }
  for (let d = 1; d <= daysInMonth; d++) {
    cells.push({ day: d, otherMonth: false });
  }
  while (cells.length % 7 !== 0) {
    cells.push({ day: cells.length - (startWeekday + daysInMonth) + 1, otherMonth: true });
  }

  calGrid.innerHTML = cells
    .map((c) => {
      const dateStr = c.otherMonth
        ? null
        : `${viewYear}-${String(viewMonth).padStart(2, "0")}-${String(c.day).padStart(2, "0")}`;
      const isToday = dateStr === todayISO();
      const isSelected = dateStr === selectedDate;
      const dayEvents = dateStr ? eventsOn(dateStr) : [];
      const dots = dayEvents
        .slice(0, 2)
        .map((e) => `<span class="cal-dot">${escapeHTML(e.title)}</span>`)
        .join("");
      const more = dayEvents.length > 2 ? `<span class="cal-dot">+${dayEvents.length - 2} more</span>` : "";

      return `
        <div class="cal-cell ${c.otherMonth ? "other-month" : ""} ${isToday ? "today" : ""}"
             style="${isSelected && !c.otherMonth ? "border-color:var(--purple);" : ""}"
             onclick="${dateStr ? `selectDate('${dateStr}')` : ""}">
          <span class="cal-date">${c.day}</span>
          ${dots}${more}
        </div>`;
    })
    .join("");
}

function selectDate(dateStr) {
  selectedDate = dateStr;
  renderGrid();
  renderDayPanel();
}

function renderDayPanel() {
  const label = new Date(`${selectedDate}T00:00:00`).toLocaleDateString(undefined, {
    weekday: "long",
    month: "long",
    day: "numeric",
  });
  document.getElementById("day-panel-title").textContent = label;

  const events = eventsOn(selectedDate).sort((a, b) => (a.start_time || "").localeCompare(b.start_time || ""));
  const el = document.getElementById("day-events-list");
  if (!events.length) {
    el.innerHTML = `<div class="empty-state"><div class="empty-icon">📭</div><p>No events on this day.</p></div>`;
    return;
  }
  el.innerHTML = events
    .map(
      (e) => `
      <div class="entry-row">
        <div class="entry-main">
          <div class="entry-title">${escapeHTML(e.title)}</div>
          <div class="entry-meta">
            <span class="badge" style="background:var(--glass); color:var(--text-secondary);">${e.event_type}</span>
            <span>${e.is_all_day ? "All day" : `${fmtTime(e.start_time)} – ${fmtTime(e.end_time)}`}</span>
            ${e.location ? `<span>📍 ${escapeHTML(e.location)}</span>` : ""}
          </div>
        </div>
        <div class="entry-actions">
          <button class="btn btn-ghost btn-sm" onclick="editEvent(${e.id})">Edit</button>
          <button class="btn btn-danger-ghost btn-sm" onclick="removeEvent(${e.id})">Delete</button>
        </div>
      </div>`
    )
    .join("");
}

function toggleTimeFields() {
  const isAllDay = document.getElementById("event-all-day").checked;
  document.getElementById("event-time-row").style.display = isAllDay ? "none" : "grid";
}
document.getElementById("event-all-day").addEventListener("change", toggleTimeFields);

function openEventModal(event = null) {
  eventForm.reset();
  document.getElementById("event-id").value = event ? event.id : "";
  document.getElementById("event-modal-title").textContent = event ? "Edit Event" : "New Event";
  document.getElementById("event-title").value = event ? event.title : "";
  document.getElementById("event-date").value = event ? event.event_date : selectedDate;
  document.getElementById("event-type").value = event ? event.event_type : "other";
  document.getElementById("event-all-day").checked = event ? event.is_all_day : false;
  document.getElementById("event-start").value = event ? event.start_time || "" : "";
  document.getElementById("event-end").value = event ? event.end_time || "" : "";
  document.getElementById("event-location").value = event ? event.location || "" : "";
  document.getElementById("event-description").value = event ? event.description || "" : "";
  toggleTimeFields();
  eventModal.classList.add("open");
}

function closeEventModal() {
  eventModal.classList.remove("open");
}

function editEvent(id) {
  const event = monthEvents.find((e) => e.id === id);
  if (event) openEventModal(event);
}

async function removeEvent(id) {
  if (!confirm("Delete this event?")) return;
  try {
    await RoutineXAPI.del(`/calendar/${id}`);
    toast("Event deleted", "success");
    loadMonth();
  } catch (err) {
    toastError(err);
  }
}

document.getElementById("new-event-btn").addEventListener("click", () => openEventModal());
document.getElementById("event-modal-close").addEventListener("click", closeEventModal);
document.getElementById("event-cancel-btn").addEventListener("click", closeEventModal);
eventModal.addEventListener("click", (e) => {
  if (e.target === eventModal) closeEventModal();
});

eventForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const id = document.getElementById("event-id").value;
  const isAllDay = document.getElementById("event-all-day").checked;
  const startTime = isAllDay ? null : document.getElementById("event-start").value || null;
  const endTime = isAllDay ? null : document.getElementById("event-end").value || null;

  if (!isAllDay && startTime && endTime && startTime >= endTime) {
    toast("End time must be after start time", "error");
    return;
  }

  const body = {
    title: document.getElementById("event-title").value.trim(),
    event_date: document.getElementById("event-date").value,
    event_type: document.getElementById("event-type").value,
    is_all_day: isAllDay,
    start_time: startTime,
    end_time: endTime,
    location: document.getElementById("event-location").value.trim() || null,
    description: document.getElementById("event-description").value.trim() || null,
  };

  try {
    if (id) {
      await RoutineXAPI.put(`/calendar/${id}`, body);
      toast("Event updated", "success");
    } else {
      await RoutineXAPI.post("/calendar", body);
      toast("Event created", "success");
    }
    closeEventModal();
    selectedDate = body.event_date;
    const [y, m] = body.event_date.split("-").map(Number);
    if (y !== viewYear || m !== viewMonth) {
      viewYear = y;
      viewMonth = m;
    }
    loadMonth();
  } catch (err) {
    toastError(err);
  }
});

document.getElementById("prev-month-btn").addEventListener("click", () => {
  viewMonth -= 1;
  if (viewMonth < 1) {
    viewMonth = 12;
    viewYear -= 1;
  }
  loadMonth();
});
document.getElementById("next-month-btn").addEventListener("click", () => {
  viewMonth += 1;
  if (viewMonth > 12) {
    viewMonth = 1;
    viewYear += 1;
  }
  loadMonth();
});

loadMonth();
