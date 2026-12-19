(() => {
  "use strict";

  const menuToggle = document.querySelector("#menu-toggle");
  const sidebar = document.querySelector("#sidebar");
  const sidebarOverlay = document.querySelector("#sidebar-overlay");
  const commandInput = document.querySelector("#natural-command");
  const themeToggle = document.querySelector("#theme-toggle");
  const themeIcon = document.querySelector("#theme-icon");
  const themeStorageKey = "crud-theme";

  const updateThemeButton = (theme) => {
    const isDark = theme === "dark";
    themeToggle?.setAttribute(
      "aria-label",
      isDark ? "Cambiar a modo claro" : "Cambiar a modo oscuro",
    );
    themeToggle?.setAttribute(
      "title",
      isDark ? "Cambiar a modo claro" : "Cambiar a modo oscuro",
    );
    if (themeIcon) themeIcon.textContent = isDark ? "☀" : "☾";
  };

  updateThemeButton(document.documentElement.dataset.theme || "light");

  themeToggle?.addEventListener("click", () => {
    const currentTheme = document.documentElement.dataset.theme;
    const nextTheme = currentTheme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = nextTheme;
    try {
      localStorage.setItem(themeStorageKey, nextTheme);
    } catch {
      // El tema sigue funcionando durante esta sesión si localStorage está bloqueado.
    }
    updateThemeButton(nextTheme);
  });

  const setSidebar = (isOpen) => {
    sidebar?.classList.toggle("is-open", isOpen);
    sidebarOverlay?.classList.toggle("is-visible", isOpen);
    menuToggle.setAttribute("aria-expanded", String(isOpen));
    document.body.classList.toggle("menu-open", isOpen);
  };

  menuToggle?.addEventListener("click", () => {
    setSidebar(!sidebar?.classList.contains("is-open"));
  });

  sidebarOverlay?.addEventListener("click", () => setSidebar(false));

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") setSidebar(false);
  });

  window.addEventListener("resize", () => {
    if (window.innerWidth > 820) setSidebar(false);
  });

  document.querySelectorAll("[data-command]").forEach((button) => {
    button.addEventListener("click", () => {
      commandInput.value = button.dataset.command;
      commandInput.focus();
    });
  });
})();
