/* Caegis light/dark theme. Loaded synchronously in <head> so the page paints in the right theme first time.
   Everyone starts on the navy (dark) theme, whatever their device setting. A visitor who picks light with
   the header button keeps it: the choice is saved in localStorage ("caegis_theme": "light" or "dark"). */
(function () {
  "use strict";
  var KEY = "caegis_theme";
  var DEFAULT = "dark";
  var root = document.documentElement;

  function saved() {
    try { var v = localStorage.getItem(KEY); return v === "light" || v === "dark" ? v : null; } catch (e) { return null; }
  }
  function current() { return root.getAttribute("data-theme") || DEFAULT; }

  function apply(theme) {
    root.setAttribute("data-theme", theme);
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", theme === "light" ? "#f9fafb" : "#081127");
    var buttons = document.querySelectorAll("[data-theme-toggle]");
    for (var i = 0; i < buttons.length; i++) {
      var next = theme === "light" ? "dark" : "light";
      buttons[i].setAttribute("aria-label", "Switch to " + next + " theme");
      buttons[i].setAttribute("title", "Switch to " + next + " theme");
    }
  }

  root.classList.add("js"); // lets the phone layout fold long sections only when they can be opened again
  apply(saved() || DEFAULT);

  document.addEventListener("DOMContentLoaded", function () {
    apply(current());
    document.addEventListener("click", function (e) {
      var btn = e.target.closest && e.target.closest("[data-theme-toggle]");
      if (!btn) return;
      var next = current() === "light" ? "dark" : "light";
      try { localStorage.setItem(KEY, next); } catch (err) { /* private mode: still switch for this page */ }
      apply(next);
      if (typeof window.caegisTrack === "function") window.caegisTrack("theme_switch", { theme: next });
    });
  });
})();
