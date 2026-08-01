/**
 * Analytics Module — Frontend
 * Talks to /api/analytics/* (JWT-protected, same as every other
 * RoutineX module). Auth header is attached via shared/js/auth.js.
 */
(function () {
  "use strict";

  const root = document.getElementById("analytics-root");
  if (!root) return;

  const API_BASE = window.ROUTINEX_API_BASE || "http://localhost:5000";
  const statusEl = document.getElementById("analytics-status");
  const periodSelect = document.getElementById("period-select");

  const charts = {};

  const PURPLE = "#8b5cf6";
  const CYAN = "#22d3ee";
  const PINK = "#fb7185";
  const AMBER = "#fbbf24";
  const GREEN = "#34d399";
  const PALETTE = [PURPLE, CYAN, PINK, AMBER, GREEN, "#60a5fa", "#f472b6"];
  const GRID_COLOR = "rgba(255,255,255,0.08)";
  const TEXT_COLOR = "#b6b0cf";

  if (window.Chart) {
    Chart.defaults.color = TEXT_COLOR;
    Chart.defaults.font.family = "Inter, system-ui, sans-serif";
  }

  function setStatus(message, isError) {
    if (!statusEl) return;
    statusEl.textContent = message || "";
    statusEl.style.color = isError ? "#fb7185" : "#fbbf24";
  }

  async function apiGet(path) {
    const res = await fetch(`${API_BASE}/api/analytics${path}`, {
      headers: { Accept: "application/json", ...RXAuth.authHeader() },
    });
    if (res.status === 401) {
      RXAuth.clearSession();
      window.location.href = RXAuth.LOGIN_PATH;
      return null;
    }
    const body = await res.json().catch(() => null);
    if (!res.ok || !body || body.success === false) {
      const msg = (body && body.error) || `Request failed (${res.status})`;
      throw new Error(msg);
    }
    return body.data;
  }

  function fmtCurrency(n) {
    if (n === null || n === undefined) return "—";
    const sign = n < 0 ? "-" : "";
    return `${sign}₹${Math.abs(n).toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;
  }

  function destroyChart(key) {
    if (charts[key]) { charts[key].destroy(); delete charts[key]; }
  }

  function renderSummary(summary) {
    document.getElementById("summary-tasks-rate").textContent = `${summary.tasks.completion_rate}%`;
    document.getElementById("summary-tasks-meta").textContent =
      `${summary.tasks.completed}/${summary.tasks.total} tasks done`;
    document.getElementById("summary-study-hours").textContent = `${summary.study.hours_this_week}h`;
    document.getElementById("summary-mood").textContent = summary.wellness.avg_mood_this_week ?? "—";
    document.getElementById("summary-finance-net").textContent = fmtCurrency(summary.finance.net_this_week);
  }

  function renderTaskTrend(data) {
    destroyChart("taskTrend");
    charts.taskTrend = new Chart(document.getElementById("chart-task-trend"), {
      type: "line",
      data: {
        labels: data.labels,
        datasets: [
          { label: "Created", data: data.created, borderColor: PURPLE, backgroundColor: "rgba(139,92,246,0.15)", tension: 0.35, fill: true },
          { label: "Completed", data: data.completed, borderColor: CYAN, backgroundColor: "rgba(34,211,238,0.15)", tension: 0.35, fill: true },
        ],
      },
      options: {
        responsive: true, interaction: { mode: "index", intersect: false },
        scales: { x: { grid: { color: GRID_COLOR } }, y: { grid: { color: GRID_COLOR }, beginAtZero: true } },
      },
    });
  }

  function renderCategoryBreakdown(data) {
    destroyChart("categoryBreakdown");
    charts.categoryBreakdown = new Chart(document.getElementById("chart-category-breakdown"), {
      type: "doughnut",
      data: {
        labels: data.labels.length ? data.labels : ["No data"],
        datasets: [{ data: data.values.length ? data.values : [1], backgroundColor: PALETTE, borderColor: "rgba(15,13,27,0.8)", borderWidth: 2 }],
      },
      options: { responsive: true, plugins: { legend: { position: "bottom" } } },
    });
  }

  function renderWellnessTrend(data) {
    destroyChart("wellnessTrend");
    charts.wellnessTrend = new Chart(document.getElementById("chart-wellness-trend"), {
      type: "line",
      data: {
        labels: data.labels,
        datasets: [{ label: "Mood (1-5)", data: data.mood, borderColor: GREEN, backgroundColor: "rgba(52,211,153,0.15)", tension: 0.35, spanGaps: true, fill: true }],
      },
      options: {
        responsive: true,
        scales: { x: { grid: { color: GRID_COLOR } }, y: { grid: { color: GRID_COLOR }, suggestedMin: 0, suggestedMax: 5 } },
      },
    });
  }

  function renderStudyBreakdown(data) {
    destroyChart("studyBreakdown");
    charts.studyBreakdown = new Chart(document.getElementById("chart-study-breakdown"), {
      type: "bar",
      data: {
        labels: data.labels.length ? data.labels : ["No data"],
        datasets: [{ label: "Minutes studied", data: data.minutes.length ? data.minutes : [0], backgroundColor: PURPLE, borderRadius: 6 }],
      },
      options: {
        responsive: true, plugins: { legend: { display: false } },
        scales: { x: { grid: { display: false } }, y: { grid: { color: GRID_COLOR }, beginAtZero: true } },
      },
    });
  }

  function renderFinanceOverview(data) {
    destroyChart("financeOverview");
    charts.financeOverview = new Chart(document.getElementById("chart-finance-overview"), {
      type: "pie",
      data: {
        labels: data.labels.length ? data.labels : ["No data"],
        datasets: [{ data: data.values.length ? data.values : [1], backgroundColor: PALETTE, borderColor: "rgba(15,13,27,0.8)", borderWidth: 2 }],
      },
      options: { responsive: true, plugins: { legend: { position: "bottom" } } },
    });
  }

  function renderHabitConsistency(data) {
    destroyChart("habitConsistency");
    charts.habitConsistency = new Chart(document.getElementById("chart-habit-consistency"), {
      type: "bar",
      data: {
        labels: data.labels.length ? data.labels : ["No habits yet"],
        datasets: [{ label: "Consistency %", data: data.completion_rate_pct.length ? data.completion_rate_pct : [0], backgroundColor: CYAN, borderRadius: 6 }],
      },
      options: {
        indexAxis: "y", responsive: true, plugins: { legend: { display: false } },
        scales: { x: { grid: { color: GRID_COLOR }, min: 0, max: 100 }, y: { grid: { display: false } } },
      },
    });
  }

  function escapeHtml(str) {
    const div = document.createElement("div");
    div.textContent = str ?? "";
    return div.innerHTML;
  }

  function renderInsights(items) {
    const list = document.getElementById("insights-list");
    list.innerHTML = "";
    if (!items || !items.length) {
      list.innerHTML = '<li class="insights-list__empty">No insights available yet.</li>';
      return;
    }
    items.forEach((item) => {
      const li = document.createElement("li");
      li.className = `insights-list__item insights-list__item--${item.type || "info"}`;
      li.innerHTML = `
        <span class="insights-list__item-title">${escapeHtml(item.title)}</span>
        <span class="insights-list__item-message">${escapeHtml(item.message)}</span>
      `;
      list.appendChild(li);
    });
  }

  async function loadAll() {
    setStatus("Loading analytics…", false);
    try {
      const [summary, taskTrend, categoryBreakdown, wellnessTrend, studyBreakdown, financeOverview, habitConsistency, insights] =
        await Promise.all([
          apiGet("/summary"),
          apiGet("/charts/task-trend?days=14"),
          apiGet("/charts/category-breakdown"),
          apiGet("/charts/wellness-trend?days=14"),
          apiGet("/charts/study-breakdown?days=30"),
          apiGet("/charts/finance-overview?days=30"),
          apiGet("/charts/habit-consistency?days=30"),
          apiGet("/insights"),
        ]);
      if (!summary) return; // redirected to login

      renderSummary(summary);
      renderTaskTrend(taskTrend);
      renderCategoryBreakdown(categoryBreakdown);
      renderWellnessTrend(wellnessTrend);
      renderStudyBreakdown(studyBreakdown);
      renderFinanceOverview(financeOverview);
      renderHabitConsistency(habitConsistency);
      renderInsights(insights);
      setStatus("", false);
    } catch (err) {
      console.error("[Analytics] load failed:", err);
      setStatus(`Couldn't load analytics: ${err.message}`, true);
    }
  }

  function triggerDownload(url) {
    const a = document.createElement("a");
    a.href = url;
    a.rel = "noopener";
    document.body.appendChild(a);
    a.click();
    a.remove();
  }

  function wireControls() {
    document.getElementById("refresh-btn")?.addEventListener("click", loadAll);
    document.getElementById("export-csv-btn")?.addEventListener("click", async () => {
      const period = periodSelect?.value || "weekly";
      // Export needs the auth header too, but a plain <a> download can't
      // send one — fetch the file as a blob and save it client-side.
      try {
        const res = await fetch(`${API_BASE}/api/analytics/export/csv?period=${encodeURIComponent(period)}`, {
          headers: RXAuth.authHeader(),
        });
        const blob = await res.blob();
        triggerDownload(URL.createObjectURL(blob));
      } catch (e) {
        setStatus(`Couldn't export CSV: ${e.message}`, true);
      }
    });
    document.getElementById("export-json-btn")?.addEventListener("click", async () => {
      const period = periodSelect?.value || "weekly";
      try {
        const res = await fetch(`${API_BASE}/api/analytics/export/json?period=${encodeURIComponent(period)}`, {
          headers: RXAuth.authHeader(),
        });
        const blob = await res.blob();
        triggerDownload(URL.createObjectURL(blob));
      } catch (e) {
        setStatus(`Couldn't export JSON: ${e.message}`, true);
      }
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    wireControls();
    loadAll();
  });
  if (document.readyState !== "loading") {
    wireControls();
    loadAll();
  }
})();
