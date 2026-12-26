/* Phone layout of the home and partners pages: the tap-to-fix example posts, the film button and the folded
   sections. Nothing here runs a request to a server. The media query must match the one in styles.css. */
(function () {
  "use strict";
  var mq = window.matchMedia("(max-width: 760px), (max-width: 960px) and (max-height: 500px)");
  var calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var saver = !!(navigator.connection && navigator.connection.saveData);
  function track(name, props) { if (typeof window.caegisTrack === "function") window.caegisTrack(name, props); }
  function $(sel, root) { return (root || document).querySelector(sel); }

  // --- Example posts. Verdict and reason are the app's real caption-check results for these captions.
  var POSTS = [
    { film: "ostrelle", who: "nia.daily", bad: "My everyday bag 💚 use code NIA15 @ostrelle", why: "No clear ad label", add: "Ad:", good: " My everyday bag 💚 use code NIA15 @ostrelle", ok: "Ad label: clear" },
    { film: "zinglo", who: "theo.eats", bad: "Ad: this drink ¦cures¦ Mondays 😂 @zinglo.drinks", why: "Can you back that up?", add: "Ad: new can, same Monday.", good: " Use code ZING20 @zinglo.drinks", ok: "Big claim: gone" },
    { film: "corvane", who: "nia.daily", bad: "Sunday best ⌚ code NIA15 #watches #style #weekend #gifts ¦#ad¦", why: "Ad label buried in hashtags", add: "Ad:", good: " Sunday best ⌚ code NIA15 #watches #style #weekend #gifts", ok: "Ad label: clear" }
  ];
  var reel = $("[data-reel]");
  if (reel) {
    var video = $("[data-reel-video]", reel), verdict = $("[data-reel-verdict]", reel), why = $("[data-reel-why]", reel);
    var who = $("[data-reel-who]", reel), cap = $("[data-reel-cap]", reel), btn = $("[data-reel-btn]", reel);
    var dots = reel.querySelectorAll(".m-count i"), at = 0, fixed = false, started = false;

    var mark = function (text, cls) { var m = document.createElement("mark"); m.className = cls; m.textContent = text; return m; };
    var state = function (good) {
      [verdict, why].forEach(function (n) { n.classList.toggle("is-bad", !good); n.classList.toggle("is-ok", good); });
      verdict.classList.toggle("is-warn", good);
    };
    var play = function () {
      if (!mq.matches || calm || saver) return;
      if (!video.getAttribute("src")) video.src = "/assets/video/p-" + POSTS[at].film + ".mp4";
      var p = video.play(); if (p && p.catch) p.catch(function () { /* autoplay blocked: the poster stays */ });
    };
    var rescan = function () { reel.classList.remove("scan"); void reel.offsetWidth; reel.classList.add("scan"); };
    var show = function (i) {
      var q = POSTS[i]; at = i; fixed = false;
      video.removeAttribute("src"); video.poster = "/assets/img/m/p-" + q.film + ".webp"; video.load(); play();
      who.textContent = q.who; cap.textContent = "";
      q.bad.split("¦").forEach(function (t, k) { if (t) cap.appendChild(k % 2 ? mark(t, "hot") : document.createTextNode(t)); });
      verdict.textContent = "Fix before posting"; why.textContent = q.why; btn.textContent = "Tap to fix it"; state(false); rescan();
      Array.prototype.forEach.call(dots, function (d, k) { d.classList.toggle("on", k <= i); });
    };
    var fix = function () {
      var q = POSTS[at]; fixed = true;
      cap.textContent = ""; cap.appendChild(mark(q.add, "ok")); cap.appendChild(document.createTextNode(q.good));
      verdict.textContent = "Review before posting"; why.textContent = q.ok; state(true);
      btn.textContent = at < POSTS.length - 1 ? "Next post" : "Check your own video";
      track("m_reel_fix", { post: String(at + 1) });
    };
    btn.addEventListener("click", function () {
      if (!fixed) fix();
      else if (at < POSTS.length - 1) show(at + 1);
      else { track("trial_cta_click", { cta: "cta_trial_m_reel" }); window.location.href = "https://app.caegis.club/"; }
    });
    if ("IntersectionObserver" in window) {
      new IntersectionObserver(function (e) {
        if (!e[0].isIntersecting) { video.pause(); return; }
        if (!started) { started = true; rescan(); }
        play();
      }, { threshold: 0.2 }).observe(reel);
    } else play();
  }

  // --- Swipe cards: whole cards only, with dots that follow the scroll
  Array.prototype.forEach.call(document.querySelectorAll(".m-swipe"), function (list) {
    var cards = list.children, n = cards.length, bar = document.createElement("p"), busy = false, moved = false;
    if (n < 2) return;
    bar.className = "m-dots"; bar.setAttribute("aria-hidden", "true");
    for (var i = 0; i < n; i++) bar.appendChild(document.createElement("i"));
    list.parentNode.insertBefore(bar, list.nextSibling);
    function sync() {
      busy = false;
      var step = cards[1].offsetLeft - cards[0].offsetLeft; if (step <= 0) return;
      var shown = Math.max(1, Math.round(list.clientWidth / step)), first = Math.min(n - shown, Math.max(0, Math.round(list.scrollLeft / step)));
      Array.prototype.forEach.call(bar.children, function (d, k) { d.classList.toggle("on", k >= first && k < first + shown); });
      if (first > 0 && !moved) { moved = true; track("m_cards_swipe"); }
    }
    list.addEventListener("scroll", function () { if (!busy) { busy = true; window.requestAnimationFrame(sync); } }, { passive: true });
    window.addEventListener("resize", sync);
    sync();
  });

  // --- Film: one big play button, then the browser's own controls
  Array.prototype.forEach.call(document.querySelectorAll("[data-film]"), function (box) {
    var v = $("video", box), b = $("[data-film-play]", box);
    b.addEventListener("click", function () {
      box.classList.add("playing"); v.controls = true; v.focus();
      var p = v.play(); if (p && p.catch) p.catch(function () { /* the controls are there */ });
      track("m_film_play");
    });
  });

  // --- Folded sections: a row opens the sections it controls
  var rows = Array.prototype.slice.call(document.querySelectorAll("[data-acc]"));
  function parts(row) { return row.getAttribute("aria-controls").split(" ").map(function (id) { return document.getElementById(id); }).filter(Boolean); }
  function set(row, open) {
    row.setAttribute("aria-expanded", open ? "true" : "false");
    parts(row).forEach(function (n) { n.classList.toggle("open", open); });
  }
  rows.forEach(function (row) {
    row.addEventListener("click", function () {
      var open = row.getAttribute("aria-expanded") !== "true";
      set(row, open);
      if (open) track("m_details_open", { section: row.getAttribute("aria-controls").split(" ")[0] });
    });
  });

  // Menu and footer links point at the desktop sections. On a phone, go to the short version, or unfold the long one.
  var SHORT = { features: "m-catches", how: "m-how", pricing: "m-price", faq: "m-faq" };
  function go(hash) {
    if (!mq.matches || !hash || hash.length < 2) return false;
    var id = hash.slice(1), el = document.getElementById(SHORT[id] || id);
    if (!el) return false;
    var fold = el.closest(".m-fold");
    if (fold) rows.forEach(function (row) { if (parts(row).indexOf(fold) >= 0) set(row, true); });
    el.scrollIntoView({ behavior: "instant" });
    return true;
  }
  document.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest('a[href*="#"]');
    if (!a || a.pathname !== window.location.pathname || a.host !== window.location.host) return;
    if (go(a.hash)) { e.preventDefault(); history.replaceState(null, "", a.hash); }
  });
  window.addEventListener("hashchange", function () { go(window.location.hash); });
  go(window.location.hash);

  // --- One event when a phone visitor scrolls past the first screen, so a real read is not counted as a bounce
  var first = $("[data-m-read]") || $("#m-catches");
  if (first && "IntersectionObserver" in window && mq.matches) {
    var seen = new IntersectionObserver(function (e) {
      if (e[0].isIntersecting) { seen.disconnect(); track("m_scrolled"); }
    }, { threshold: 0.5 });
    seen.observe(first);
  }
})();
