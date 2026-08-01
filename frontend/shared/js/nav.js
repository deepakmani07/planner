/**
 * RoutineX — shared global top bar.
 * Auto-injects a slim cross-module nav strip at the top of every
 * protected page so a person can jump between Productivity, Wellness,
 * Analytics, and Settings, and sign out, without editing every
 * existing module page's HTML by hand.
 *
 * Include after shared/js/auth.js:
 *   <script src="../shared/js/nav.js"></script>
 */
(function () {
  const SECTIONS = [
    { key: "productivity", label: "Productivity", href: "../productivity/index.html" },
    { key: "wellness", label: "Wellness", href: "../wellness/index.html" },
    { key: "analytics", label: "Analytics", href: "../analytics/index.html" },
    { key: "settings", label: "Settings", href: "../settings/index.html" },
  ];

  function currentSection() {
    const path = window.location.pathname;
    if (path.includes("/wellness/")) return "wellness";
    if (path.includes("/analytics/")) return "analytics";
    if (path.includes("/settings/")) return "settings";
    if (path.includes("/productivity/")) return "productivity";
    return null;
  }

  function injectStyles() {
    if (document.getElementById("rx-globalnav-styles")) return;
    const style = document.createElement("style");
    style.id = "rx-globalnav-styles";
    style.textContent = `
      #rx-globalnav {
        display: flex; align-items: center; gap: 4px;
        padding: 8px 16px; background: #14121f; border-bottom: 1px solid rgba(255,255,255,0.08);
        font-family: system-ui, -apple-system, sans-serif; font-size: 0.82rem;
        position: sticky; top: 0; z-index: 1000; flex-wrap: wrap;
      }
      #rx-globalnav .rx-gn-brand {
        font-weight: 700; color: #f1eefc; margin-right: 12px; letter-spacing: 0.02em;
      }
      #rx-globalnav a {
        color: #b6b0cf; text-decoration: none; padding: 6px 10px; border-radius: 8px;
        transition: background 0.15s ease, color 0.15s ease;
      }
      #rx-globalnav a:hover { background: rgba(255,255,255,0.08); color: #f1eefc; }
      #rx-globalnav a.rx-gn-active { background: rgba(139,92,246,0.25); color: #f1eefc; }
      #rx-globalnav .rx-gn-spacer { flex: 1 1 auto; }
      #rx-globalnav .rx-gn-user { color: #b6b0cf; margin-right: 8px; }
      #rx-globalnav button.rx-gn-logout {
        background: transparent; border: 1px solid rgba(255,255,255,0.18); color: #f1eefc;
        padding: 5px 10px; border-radius: 8px; cursor: pointer; font-size: 0.8rem;
      }
      #rx-globalnav button.rx-gn-logout:hover { background: rgba(255,255,255,0.08); }
    `;
    document.head.appendChild(style);
  }

  function render() {
    injectStyles();
    const active = currentSection();
    const user = window.RXAuth ? RXAuth.getCurrentUser() : null;

    const bar = document.createElement("div");
    bar.id = "rx-globalnav";

    const brand = document.createElement("span");
    brand.className = "rx-gn-brand";
    brand.textContent = "RoutineX";
    bar.appendChild(brand);

    SECTIONS.forEach((s) => {
      const a = document.createElement("a");
      a.href = s.href;
      a.textContent = s.label;
      if (s.key === active) a.classList.add("rx-gn-active");
      bar.appendChild(a);
    });

    const spacer = document.createElement("div");
    spacer.className = "rx-gn-spacer";
    bar.appendChild(spacer);

    if (user && user.name) {
      const who = document.createElement("span");
      who.className = "rx-gn-user";
      who.textContent = user.name;
      bar.appendChild(who);
    }

    const logoutBtn = document.createElement("button");
    logoutBtn.className = "rx-gn-logout";
    logoutBtn.textContent = "Sign out";
    logoutBtn.addEventListener("click", () => {
      if (window.RXAuth) RXAuth.logout();
    });
    bar.appendChild(logoutBtn);

    document.body.insertBefore(bar, document.body.firstChild);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", render);
  } else {
    render();
  }
})();
