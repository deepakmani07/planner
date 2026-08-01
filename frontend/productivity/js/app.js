/**
 * RoutineX — app shell shared by every productivity page.
 * Renders the sidebar nav into #sidebar-mount and wires up the
 * mobile off-canvas toggle. Include after api.js, before the
 * page-specific script.
 */

const NAV_ITEMS = [
  { href: "index.html", label: "Dashboard", icon: "grid" },
  { href: "goals.html", label: "Goals", icon: "target" },
  { href: "planner.html", label: "Planner", icon: "clock" },
  { href: "tasks.html", label: "Tasks", icon: "check-square" },
  { href: "calendar.html", label: "Calendar", icon: "calendar" },
  { href: "reminders.html", label: "Reminders", icon: "bell" },
  { href: "study.html", label: "Study Tracker", icon: "book" },
  { href: "work.html", label: "Work Tracker", icon: "briefcase" },
];

const ICONS = {
  grid: '<path d="M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z" stroke-width="1.6" stroke-linejoin="round"/>',
  target:
    '<circle cx="12" cy="12" r="8.5" stroke-width="1.6"/><circle cx="12" cy="12" r="4.5" stroke-width="1.6"/><circle cx="12" cy="12" r="0.9" fill="currentColor" stroke="none"/>',
  clock:
    '<circle cx="12" cy="12" r="9" stroke-width="1.6"/><path d="M12 7v5l3.5 2" stroke-width="1.6" stroke-linecap="round"/>',
  "check-square":
    '<rect x="3.5" y="3.5" width="17" height="17" rx="3.5" stroke-width="1.6"/><path d="M8 12.5l2.5 2.5L16 9.5" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>',
  calendar:
    '<rect x="3.5" y="5" width="17" height="16" rx="2.5" stroke-width="1.6"/><path d="M3.5 9.5h17M8 3v4M16 3v4" stroke-width="1.6" stroke-linecap="round"/>',
  bell: '<path d="M6 9a6 6 0 0112 0c0 4 1.5 5.5 1.5 5.5H4.5S6 13 6 9z" stroke-width="1.6" stroke-linejoin="round"/><path d="M9.5 17a2.5 2.5 0 005 0" stroke-width="1.6"/>',
  book: '<path d="M4 4.5A2.5 2.5 0 016.5 3H12v18H6.5A2.5 2.5 0 014 18.5v-14z" stroke-width="1.6" stroke-linejoin="round"/><path d="M20 4.5A2.5 2.5 0 0017.5 3H12v18h5.5A2.5 2.5 0 0020 18.5v-14z" stroke-width="1.6" stroke-linejoin="round"/>',
  briefcase:
    '<rect x="3" y="7.5" width="18" height="12" rx="2.5" stroke-width="1.6"/><path d="M8.5 7.5V6a2 2 0 012-2h3a2 2 0 012 2v1.5M3 12.5h18" stroke-width="1.6" stroke-linecap="round"/>',
};

function currentPage() {
  const path = window.location.pathname.split("/").pop();
  return path === "" ? "index.html" : path;
}

function renderSidebar(activePage) {
  const mount = document.getElementById("sidebar-mount");
  if (!mount) return;

  const items = NAV_ITEMS.map((item) => {
    const isActive = item.href === activePage;
    return `
      <li class="nav-item${isActive ? " active" : ""}">
        <a href="${item.href}">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor">${ICONS[item.icon]}</svg>
          <span>${item.label}</span>
        </a>
      </li>`;
  }).join("");

  mount.innerHTML = `
    <div class="sidebar-brand">
      <div class="mark">R</div>
      <div class="brand-text">RoutineX<small>Productivity Suite</small></div>
    </div>
    <ul class="nav-list">${items}</ul>
    <div class="sidebar-foot">Productivity &amp; Wellness Companion</div>
  `;

  document.body.insertAdjacentHTML(
    "beforeend",
    '<div class="sidebar-scrim" id="sidebar-scrim"></div>'
  );

  const sidebar = document.querySelector(".sidebar");
  const scrim = document.getElementById("sidebar-scrim");
  const menuBtn = document.getElementById("mobile-menu-btn");

  const closeDrawer = () => {
    sidebar.classList.remove("open");
    scrim.classList.remove("open");
  };
  const openDrawer = () => {
    sidebar.classList.add("open");
    scrim.classList.add("open");
  };

  if (menuBtn) menuBtn.addEventListener("click", openDrawer);
  scrim.addEventListener("click", closeDrawer);
  mount.querySelectorAll("a").forEach((a) => a.addEventListener("click", closeDrawer));
}

document.addEventListener("DOMContentLoaded", () => {
  renderSidebar(currentPage());
});
