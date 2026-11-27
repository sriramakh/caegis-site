/* Regional copy: ?region= override, localStorage preference, /api/geo, then timezone/language.
   Prefixed paths /in/, /us/, /uk/ are the canonical variants. The unprefixed site is US-style x-default.
   Does not auto-redirect crawlers, and never bounces someone already on a prefixed URL (except ?region=). */
(function () {
  "use strict";
  var KEY = "caegis_region";
  var PREFIX = { in: "/in", us: "/us", uk: "/uk" };

  function prefixOf(pathname) {
    if (pathname === "/in" || pathname.indexOf("/in/") === 0) return "in";
    if (pathname === "/us" || pathname.indexOf("/us/") === 0) return "us";
    if (pathname === "/uk" || pathname.indexOf("/uk/") === 0) return "uk";
    return "";
  }

  function restPath(pathname) {
    var cur = prefixOf(pathname);
    var rest = cur ? pathname.slice(("/" + cur).length) : pathname;
    if (!rest) rest = "/";
    return rest;
  }

  function urlFor(region, pathname, search, hash) {
    var rest = restPath(pathname);
    var path = PREFIX[region] + (rest === "/" ? "/" : rest);
    var params = new URLSearchParams(search || "");
    params.delete("region");
    var q = params.toString();
    return path + (q ? "?" + q : "") + (hash || "");
  }

  function isBot() {
    return /bot|crawl|spider|slurp|facebookexternalhit|preview|lighthouse|pagespeed|bingpreview|wget|curl|semrush|ahrefs|duckduck/i.test(navigator.userAgent || "");
  }

  function valid(region) {
    return region === "in" || region === "us" || region === "uk";
  }

  function persist(region) {
    try { localStorage.setItem(KEY, region); } catch (e) { /* private mode */ }
  }

  function readStored() {
    try { return localStorage.getItem(KEY) || ""; } catch (e) { return ""; }
  }

  function navigate(region) {
    var dest = urlFor(region, location.pathname, location.search, location.hash);
    var here = location.pathname + location.search + location.hash;
    if (dest !== here && dest.split("#")[0] !== (location.pathname + location.search)) {
      location.replace(dest);
      return true;
    }
    // If only the hash differs we leave it; if already there, no-op.
    if (dest !== here && dest.split("#")[0] === (location.pathname + (function () {
      var p = new URLSearchParams(location.search); p.delete("region");
      var q = p.toString(); return q ? "?" + q : "";
    })())) {
      // query cleanup
      location.replace(dest);
      return true;
    }
    return false;
  }

  // Simpler navigate
  function go(region) {
    var dest = urlFor(region, location.pathname, location.search, location.hash);
    var params = new URLSearchParams(location.search);
    params.delete("region");
    var cleaned = location.pathname + (params.toString() ? "?" + params.toString() : "") + location.hash;
    if (dest !== cleaned) {
      location.replace(dest);
      return true;
    }
    // Still strip a bare ?region= if we are already on the right path
    if (location.search.indexOf("region=") !== -1) {
      location.replace(dest);
      return true;
    }
    return false;
  }

  var params = new URLSearchParams(location.search);
  var forced = (params.get("region") || "").toLowerCase();
  if (forced === "gb") forced = "uk";
  if (valid(forced)) {
    persist(forced);
    if (go(forced)) return;
  }

  var stored = readStored();
  var current = prefixOf(location.pathname);
  // Honour a saved preference when the visitor is on an unprefixed (x-default) URL.
  if (!current && valid(stored) && stored !== "us") {
    if (go(stored)) return;
  }

  function fallbackRegion() {
    var tz = "";
    try { tz = Intl.DateTimeFormat().resolvedOptions().timeZone || ""; } catch (e) { tz = ""; }
    var langs = [];
    try {
      langs = (navigator.languages && navigator.languages.length ? navigator.languages : [navigator.language]).map(function (l) { return (l || "").toLowerCase(); });
    } catch (e) { langs = []; }
    if (tz === "Asia/Kolkata" || tz === "Asia/Calcutta" || langs.some(function (l) { return l === "en-in" || l.indexOf("hi") === 0; })) return "in";
    if (tz === "Europe/London" || langs.some(function (l) { return l === "en-gb"; })) return "uk";
    return "";
  }

  function applyDetected(region) {
    if (!valid(region)) return;
    if (region === "us") return; // stay on x-default
    if (prefixOf(location.pathname)) return; // already on a chosen/prefixed variant
    persist(region);
    go(region);
  }

  if (!current && !valid(stored) && !isBot()) {
    var controller = typeof AbortController === "function" ? new AbortController() : null;
    var timedOut = false;
    var timer = setTimeout(function () {
      timedOut = true;
      if (controller) try { controller.abort(); } catch (e) { /* ignore */ }
      applyDetected(fallbackRegion());
    }, 800);
    var opts = { headers: { "Accept": "application/json" }, credentials: "same-origin" };
    if (controller) opts.signal = controller.signal;
    fetch("/api/geo", opts).then(function (r) { return r.ok ? r.json() : {}; }).then(function (j) {
      if (timedOut) return;
      clearTimeout(timer);
      var region = (j && j.region) ? String(j.region).toLowerCase() : "";
      if (region === "gb") region = "uk";
      applyDetected(valid(region) ? region : fallbackRegion());
    }).catch(function () {
      if (timedOut) return;
      clearTimeout(timer);
      applyDetected(fallbackRegion());
    });
  }

  document.addEventListener("click", function (e) {
    var el = e.target && e.target.closest && e.target.closest("[data-set-region]");
    if (!el) return;
    var region = el.getAttribute("data-set-region");
    if (valid(region)) persist(region);
  });
})();
