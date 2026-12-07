/* Plain JavaScript for SWAPSPACE UI controls (no external libraries). */

document.addEventListener("DOMContentLoaded", function () {
  // 1. Accessible mobile navigation menu toggle.
  var navToggle = document.getElementById("nav-toggle");
  var primaryNav = document.getElementById("primary-nav");

  if (navToggle && primaryNav) {
    var openIcon = navToggle.querySelector(".nav-toggle__icon-open");
    var closeIcon = navToggle.querySelector(".nav-toggle__icon-close");

    function setMenuOpen(isOpen) {
      primaryNav.classList.toggle("is-open", isOpen);
      navToggle.setAttribute("aria-expanded", isOpen ? "true" : "false");
      if (openIcon && closeIcon) {
        openIcon.hidden = isOpen;
        closeIcon.hidden = !isOpen;
      }
    }

    navToggle.addEventListener("click", function () {
      var currentlyOpen = navToggle.getAttribute("aria-expanded") === "true";
      setMenuOpen(!currentlyOpen);
    });

    // Close the mobile menu when pressing Escape.
    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && primaryNav.classList.contains("is-open")) {
        setMenuOpen(false);
        navToggle.focus();
      }
    });

    // Close the mobile menu when a link inside it is activated on small screens.
    primaryNav.addEventListener("click", function (event) {
      if (event.target.closest("a") && window.innerWidth < 768) {
        setMenuOpen(false);
      }
    });

    // Reset menu state when resizing to desktop width.
    window.addEventListener("resize", function () {
      if (window.innerWidth >= 768 && primaryNav.classList.contains("is-open")) {
        setMenuOpen(false);
      }
    });
  }

  // 2. Allow dismissing flash messages cleanly.
  document.addEventListener("click", function (event) {
    var closeButton = event.target.closest("[data-dismiss-flash]");
    if (!closeButton) {
      return;
    }
    var flashItem = closeButton.closest(".flash");
    if (flashItem) {
      flashItem.remove();
    }
  });

  // 3. Disable submit buttons on first submit to prevent accidental duplicate requests.
  document.addEventListener("submit", function (event) {
    var form = event.target;
    if (!form || form.tagName !== "FORM") {
      return;
    }
    var buttons = form.querySelectorAll('button[type="submit"], input[type="submit"]');
    buttons.forEach(function (btn) {
      btn.disabled = true;
    });
  });
});
