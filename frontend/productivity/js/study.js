/**
 * Study Tracker module — CRUD + aggregated stats against /api/study.
 */

const sessionsList = document.getElementById("sessions-list");
const sessionModal = document.getElementById("session-modal");
const sessionForm = document.getElementById("session-form");

let currentSessions = [];

async function loadStudyStats() {
  try {
    const stats = await RoutineXAPI.get("/study/stats?days=30");
    renderStudyStats(stats);
  } catch (err) {
    toastError(err);
  }
}

function renderStudyStats(s) {
  const topSubject = Object.entries(s.minutes_by_subject).sort((a, b) => b[1] - a[1])[0];
  const cards = [
    { label: "Total time (30d)", value: `${s.total_hours}h`, sub: `${s.session_count} sessions` },
    { label: "Current streak", value: `${s.current_streak_days}`, sub: "days in a row", cls: s.current_streak_days > 0 ? "up" : "" },
    { label: "Avg. productivity", value: s.average_productivity_rating ?? "—", sub: "out of 5" },
    { label: "Top subject", value: topSubject ? topSubject[0] : "—", sub: topSubject ? `${Math.round(topSubject[1] / 60 * 10) / 10}h logged` : "no data yet" },
  ];
  document.getElementById("study-stat-cards").innerHTML = cards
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

async function loadSessions() {
  const params = new URLSearchParams();
  const subject = document.getElementById("filter-subject").value.trim();
  const type = document.getElementById("filter-type").value;
  const start = document.getElementById("filter-start").value;
  const end = document.getElementById("filter-end").value;
  if (subject) params.set("subject", subject);
  if (type) params.set("session_type", type);
  if (start) params.set("start", start);
  if (end) params.set("end", end);

  try {
    currentSessions = await RoutineXAPI.get(`/study?${params.toString()}`);
    renderSessions(currentSessions);
  } catch (err) {
    toastError(err);
  }
}

function renderSessions(sessions) {
  if (!sessions.length) {
    sessionsList.innerHTML = `<div class="empty-state"><div class="empty-icon">📚</div><p>No study sessions logged yet. Log your first one above.</p></div>`;
    return;
  }
  sessionsList.innerHTML = sessions
    .map(
      (s) => `
      <div class="entry-row">
        <div class="entry-main">
          <div class="entry-title">${escapeHTML(s.subject)}${s.topic ? ` — ${escapeHTML(s.topic)}` : ""}</div>
          <div class="entry-meta">
            <span class="badge" style="background:var(--glass); color:var(--text-secondary);">${s.session_type.replace("_", " ")}</span>
            <span>📅 ${fmtDateShort(s.session_date)}</span>
            <span>⏱ ${s.duration_minutes} min</span>
            ${s.productivity_rating ? `<span>⭐ ${s.productivity_rating}/5</span>` : ""}
          </div>
        </div>
        <div class="entry-actions">
          <button class="btn btn-ghost btn-sm" onclick="editSession(${s.id})">Edit</button>
          <button class="btn btn-danger-ghost btn-sm" onclick="removeSession(${s.id})">Delete</button>
        </div>
      </div>`
    )
    .join("");
}

function openSessionModal(session = null) {
  sessionForm.reset();
  document.getElementById("session-id").value = session ? session.id : "";
  document.getElementById("session-modal-title").textContent = session ? "Edit Session" : "Log Study Session";
  document.getElementById("session-subject").value = session ? session.subject : "";
  document.getElementById("session-topic").value = session ? session.topic || "" : "";
  document.getElementById("session-type").value = session ? session.session_type : "reading";
  document.getElementById("session-date").value = session ? session.session_date : todayISO();
  document.getElementById("session-duration").value = session ? session.duration_minutes : 30;
  document.getElementById("session-rating").value = session && session.productivity_rating ? session.productivity_rating : "";
  document.getElementById("session-notes").value = session ? session.notes || "" : "";
  sessionModal.classList.add("open");
}

function closeSessionModal() {
  sessionModal.classList.remove("open");
}

function editSession(id) {
  const session = currentSessions.find((s) => s.id === id);
  if (session) openSessionModal(session);
}

async function removeSession(id) {
  if (!confirm("Delete this study session?")) return;
  try {
    await RoutineXAPI.del(`/study/${id}`);
    toast("Session deleted", "success");
    loadSessions();
    loadStudyStats();
  } catch (err) {
    toastError(err);
  }
}

document.getElementById("new-session-btn").addEventListener("click", () => openSessionModal());
document.getElementById("session-modal-close").addEventListener("click", closeSessionModal);
document.getElementById("session-cancel-btn").addEventListener("click", closeSessionModal);
sessionModal.addEventListener("click", (e) => {
  if (e.target === sessionModal) closeSessionModal();
});

sessionForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const id = document.getElementById("session-id").value;
  const rating = document.getElementById("session-rating").value;
  const body = {
    subject: document.getElementById("session-subject").value.trim(),
    topic: document.getElementById("session-topic").value.trim() || null,
    session_type: document.getElementById("session-type").value,
    session_date: document.getElementById("session-date").value,
    duration_minutes: Number(document.getElementById("session-duration").value) || 0,
    productivity_rating: rating ? Number(rating) : null,
    notes: document.getElementById("session-notes").value.trim() || null,
  };

  try {
    if (id) {
      await RoutineXAPI.put(`/study/${id}`, body);
      toast("Session updated", "success");
    } else {
      await RoutineXAPI.post("/study", body);
      toast("Session logged", "success");
    }
    closeSessionModal();
    loadSessions();
    loadStudyStats();
  } catch (err) {
    toastError(err);
  }
});

["filter-type", "filter-start", "filter-end"].forEach((id) =>
  document.getElementById(id).addEventListener("change", loadSessions)
);
document.getElementById("filter-subject").addEventListener("input", debounce(loadSessions, 400));

loadStudyStats();
loadSessions();
