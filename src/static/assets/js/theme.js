/* Caegis light/dark theme. Loaded synchronously in <head> so the page paints in the right theme first time.
   The visitor's choice is kept in localStorage ("caegis_theme": "light" or "dark"); with no choice the site
   follows the device setting (prefers-color-scheme). The header button switches theme and saves the choice. */
(function () {
  "use strict";
  var KEY = "caegis_theme";
  var root = document.documentElement;
  var media = window.matchMedia ? window.matchMedia("(prefers-color-scheme: light)") : null;

  function saved() {
    try { var v = localStorage.getItem(KEY); return v === "light" || v === "dark" ? v : null; } catch (e) { return null; }
  }
  function system() { return media && media.matches ? "light" : "dark"; }
  function current() { return root.getAttribute("data-theme") || system(); }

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

  apply(saved() || system());

  // Follow the device setting live, until the visitor picks a theme themselves.
  if (media) {
    var follow = function () { if (!saved()) apply(system()); };
    if (media.addEventListener) media.addEventListener("change", follow);
    else if (media.addListener) media.addListener(follow);
  }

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
