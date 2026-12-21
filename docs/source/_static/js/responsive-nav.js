/**
 * Responsive navigation & sidebar drawer handler for Sphinx Book Theme.
 *
 * Fixes an upstream sphinx-book-theme + pydata-sphinx-theme selector conflict
 * where `document.querySelector(".primary-toggle")` / `".secondary-toggle"`
 * binds only to the hidden `#pst-header` buttons instead of the visible
 * `.bd-header-article` buttons.
 */
(function () {
  "use strict";

  const PRIMARY_DESKTOP_MQ = window.matchMedia("(min-width: 960px)");
  const SECONDARY_DESKTOP_MQ = window.matchMedia("(min-width: 1200px)");

  function runWhenReady(fn) {
    if (document.readyState !== "loading") {
      fn();
    } else {
      document.addEventListener("DOMContentLoaded", fn);
    }
  }

  function moveChildrenAndClasses(fromEl, toEl) {
    while (fromEl.firstChild) {
      toEl.appendChild(fromEl.firstChild);
    }
    Array.from(fromEl.classList).forEach((cls) => {
      fromEl.classList.remove(cls);
      toEl.classList.add(cls);
    });
  }

  function ensureCloseHeader(dialog, label) {
    if (dialog.querySelector(".mobile-drawer-topbar")) {
      return;
    }
    const bar = document.createElement("div");
    bar.className = "mobile-drawer-topbar";
    bar.innerHTML =
      `<span class="mobile-drawer-title">${label}</span>` +
      `<button type="button" class="mobile-drawer-close" aria-label="Close ${label}">` +
      `<i class="fa-solid fa-xmark" aria-hidden="true"></i>` +
      `</button>`;
    bar.querySelector(".mobile-drawer-close").addEventListener("click", () => {
      dialog.close();
    });
    dialog.insertBefore(bar, dialog.firstChild);
  }

  function removeCloseHeader(container) {
    const bar = container.querySelector(".mobile-drawer-topbar");
    if (bar) {
      bar.remove();
    }
  }

  function isBackdropClick(dialog, event) {
    const rect = dialog.getBoundingClientRect();
    return (
      event.clientX < rect.left ||
      event.clientX > rect.right ||
      event.clientY < rect.top ||
      event.clientY > rect.bottom
    );
  }

  function openSidebarModal(sidebar, dialog, title, closeOnAnchorClick) {
    if (!sidebar || !dialog || dialog.open) {
      return;
    }
    const previouslyFocused = document.activeElement;
    moveChildrenAndClasses(sidebar, dialog);
    ensureCloseHeader(dialog, title);
    dialog.classList.add("mobile-sidebar-drawer");
    document.documentElement.classList.add("drawer-open");
    dialog.showModal();

    const onBackdrop = (event) => {
      if (isBackdropClick(dialog, event)) {
        dialog.close();
      }
    };

    const onKeydown = (event) => {
      if (event.key === "Escape") {
        event.preventDefault();
        event.stopPropagation();
        dialog.close();
      }
    };

    const onLinkClick = (event) => {
      const link = event.target.closest("a[href]");
      if (!link) return;
      if (closeOnAnchorClick || link.getAttribute("href").startsWith("#")) {
        dialog.close();
      }
    };

    dialog.addEventListener("click", onBackdrop);
    dialog.addEventListener("keydown", onKeydown);
    dialog.addEventListener("click", onLinkClick);

    dialog.addEventListener(
      "close",
      () => {
        dialog.removeEventListener("click", onBackdrop);
        dialog.removeEventListener("keydown", onKeydown);
        dialog.removeEventListener("click", onLinkClick);
        removeCloseHeader(dialog);
        dialog.classList.remove("mobile-sidebar-drawer");
        moveChildrenAndClasses(dialog, sidebar);
        document.documentElement.classList.remove("drawer-open");
        if (previouslyFocused && typeof previouslyFocused.focus === "function") {
          previouslyFocused.focus();
        }
      },
      { once: true }
    );
  }

  function initResponsiveSidebars() {
    const primarySidebar = document.getElementById("pst-primary-sidebar");
    const primaryDialog = document.getElementById("pst-primary-sidebar-modal");
    const secondarySidebar = document.getElementById("pst-secondary-sidebar");
    const secondaryDialog = document.getElementById("pst-secondary-sidebar-modal");

    // Bind ALL primary toggle buttons (including the visible one inside .bd-header-article)
    document.querySelectorAll(".bd-header-article .primary-toggle").forEach((btn) => {
      btn.addEventListener(
        "click",
        (event) => {
          event.preventDefault();
          event.stopImmediatePropagation();
          btn.blur();

          if (PRIMARY_DESKTOP_MQ.matches) {
            if (primarySidebar) {
              primarySidebar.classList.toggle("pst-sidebar-hidden");
            }
          } else {
            openSidebarModal(primarySidebar, primaryDialog, "Navigation", false);
          }
        },
        true
      );
    });

    // Bind ALL secondary ("On this page") toggle buttons
    document.querySelectorAll(".bd-header-article .secondary-toggle").forEach((btn) => {
      btn.addEventListener(
        "click",
        (event) => {
          event.preventDefault();
          event.stopImmediatePropagation();
          btn.blur();

          if (!SECONDARY_DESKTOP_MQ.matches) {
            openSidebarModal(secondarySidebar, secondaryDialog, "On This Page", true);
          }
        },
        true
      );
    });

    // Auto-close mobile drawers if user rotates or widens viewport to desktop
    PRIMARY_DESKTOP_MQ.addEventListener("change", (e) => {
      if (e.matches && primaryDialog && primaryDialog.open) {
        primaryDialog.close();
      }
    });
    SECONDARY_DESKTOP_MQ.addEventListener("change", (e) => {
      if (e.matches && secondaryDialog && secondaryDialog.open) {
        secondaryDialog.close();
      }
    });

    // Wrap wide tables in a horizontal scroll wrapper on small screens
    document.querySelectorAll(".bd-article table").forEach((table) => {
      if (
        table.parentElement &&
        !table.parentElement.classList.contains("table-responsive-wrap")
      ) {
        const wrapper = document.createElement("div");
        wrapper.className = "table-responsive-wrap";
        table.parentNode.insertBefore(wrapper, table);
        wrapper.appendChild(table);
      }
    });
  }

  runWhenReady(initResponsiveSidebars);
})();
