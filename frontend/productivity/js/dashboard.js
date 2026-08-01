/**
 * Dashboard module — read-only aggregation view.
 */

document.getElementById("date-subtitle").textContent = new Date().toLocaleDateString(undefined, {
  weekday: "long",
  month: "long",
  day: "numeric",
  year: "numeric",
});

async function loadDashboard() {
  try {
    const [summary, todayData, upcoming] = await Promise.all([
      RoutineXAPI.get("/dashboard/summary"),
      RoutineXAPI.get("/dashboard/today"),
      RoutineXAPI.get("/dashboard/upcoming?days=7"),
    ]);
    renderStatCards(summary);
    renderPulse(summary, todayData);
    renderWeek(summary);
    renderTodayTasks(todayData.tasks);
    renderUpcoming(upcoming);
  } catch (err) {
    toastError(err);
  }
}

function renderStatCards(s) {
  const cards = [
    {
      label: "Goals",
      value: `${s.goals.completed}/${s.goals.total}`,
      sub: `${s.goals.completion_rate}% complete`,
      cls: s.goals.completion_rate >= 50 ? "up" : "",
    },
    {
      label: "Tasks",
      value: `${s.tasks.pending}`,
      sub: s.tasks.overdue > 0 ? `${s.tasks.overdue} overdue` : "all on track",
      cls: s.tasks.overdue > 0 ? "down" : "up",
    },
    {
      label: "Planner (today)",
      value: `${s.planner.today_completed}/${s.planner.today_total}`,
      sub: "blocks completed",
      cls: "",
    },
    {
      label: "Reminders",
      value: `${s.reminders.active}`,
      sub: `${s.reminders.due_soon} due within 24h`,
      cls: s.reminders.due_soon > 0 ? "warn" : "",
    },
  ];

  document.getElementById("stat-cards").innerHTML = cards
    .map(
      (c) => `
      <div class="glass-card stat-card">
        <span class="stat-label">${c.label}</span>
        <span class="stat-value">${c.value}</span>
        <span class="stat-sub ${c.cls}">${c.sub}</span>
      </div>`
    )
    .join("");

  document.getElementById("stat-events-today").textContent = s.calendar.events_today;
  document.getElementById("stat-reminders").textContent = s.reminders.active;
  document.getElementById("stat-overdue").textContent = s.tasks.overdue;
}

function renderPulse(s, todayData) {
  const totalToday = todayData.tasks.length;
  const doneToday = todayData.tasks.filter((t) => t.status === "completed").length;
  const pct = totalToday ? Math.round((doneToday / totalToday) * 100) : 0;

  document.getElementById("pulse-ring").style.setProperty("--pct", pct);
  document.getElementById("pulse-value").textContent = `${pct}%`;

  const parts = [];
  if (totalToday) parts.push(`${doneToday} of ${totalToday} tasks done`);
  else parts.push("No tasks due today");
  if (s.planner.today_total) parts.push(`${s.planner.today_completed}/${s.planner.today_total} planner blocks done`);
  document.getElementById("focus-summary").textContent = parts.join(" · ");
}

function renderWeek(s) {
  const studyHours = (s.study.minutes_last_7_days / 60).toFixed(1);
  const workHours = s.work.hours_last_7_days.toFixed(1);
  document.getElementById("week-study-hours").textContent = `${studyHours}h`;
  document.getElementById("week-work-hours").textContent = `${workHours}h`;
  document.getElementById("week-study-bar").style.width = `${Math.min(100, (studyHours / 20) * 100)}%`;
  document.getElementById("week-work-bar").style.width = `${Math.min(100, (workHours / 40) * 100)}%`;
}

function renderTodayTasks(tasks) {
  const el = document.getElementById("today-tasks-list");
  if (!tasks.length) {
    el.innerHTML = emptyState("Nothing due today. Enjoy the breathing room.");
    return;
  }
  el.innerHTML = tasks
    .map(
      (t) => `
      <div class="entry-row ${t.status === "completed" ? "completed" : ""}">
        <div class="entry-main">
          <div class="entry-title">${escapeHTML(t.title)}</div>
          <div class="entry-meta">
            <span class="badge badge-${t.priority}">${t.priority}</span>
            <span class="badge badge-${t.status}">${t.status.replace("_", " ")}</span>
          </div>
        </div>
      </div>`
    )
    .join("");
}

function renderUpcoming(u) {
  const el = document.getElementById("upcoming-list");
  const items = [
    ...u.tasks.map((t) => ({ title: t.title, date: t.due_date, type: "Task", badge: t.priority })),
    ...u.events.map((e) => ({ title: e.title, date: e.event_date, type: "Event", badge: e.event_type })),
    ...u.goals.map((g) => ({ title: g.title, date: g.target_date, type: "Goal due", badge: g.priority })),
  ].sort((a, b) => (a.date || "").localeCompare(b.date || ""));

  if (!items.length) {
    el.innerHTML = emptyState("Nothing on the horizon for the next 7 days.");
    return;
  }

  el.innerHTML = items
    .slice(0, 8)
    .map(
      (i) => `
      <div class="entry-row">
        <div class="entry-main">
          <div class="entry-title">${escapeHTML(i.title)}</div>
          <div class="entry-meta">
            <span>${i.type}</span>
            <span>${fmtDateShort(i.date)}</span>
            <span class="badge badge-${i.badge}">${i.badge}</span>
          </div>
        </div>
      </div>`
    )
    .join("");
}

function emptyState(msg) {
  return `<div class="empty-state"><div class="empty-icon">✓</div><p>${msg}</p></div>`;
}

loadDashboard();
