/* Regional site by visitor location: India -> /in/, UK -> /uk/, US and everywhere else -> the
   unprefixed (US-style, x-default) site.

   Order: ?region= override, a switcher choice made in this visit, then the visitor's IP country
   (/api/geo), with timezone/language as the fallback when the lookup gives no answer in time.

   - A manual choice (the IN/US/UK switcher or ?region=) lasts for this browser session only
     (sessionStorage). Earlier versions kept every choice, and every detected region, in localStorage
     for ever, so after one click on the switcher (or one wrong guess) detection never ran again.
   - Detection runs on the unprefixed site, and also when someone arrives from outside the site
     (search result, shared link, bookmark) on another region's prefixed page, e.g. a UK visitor
     opening a /us/ link. Moving between pages inside the site never redirects.
   - A country without its own variant (e.g. AU) keeps whatever page was opened.
   - Crawlers are never redirected (they read hreflang instead). */
(function () {
  "use strict";
  var CHOICE_KEY = "caegis_region_choice";   // sessionStorage: manual choice this visit
  var DETECTED_KEY = "caegis_region_geo";    // sessionStorage: detection result, one lookup per visit
  var LEGACY_KEY = "caegis_region";          // localStorage from earlier versions: removed
  var PREFIX = { in: "/in", us: "/us", uk: "/uk" };
  var GEO_TIMEOUT_MS = 1500;

  function session(op, key, value) {
    try {
      if (op === "get") return sessionStorage.getItem(key) || "";
      sessionStorage.setItem(key, value);
    } catch (e) { /* storage blocked: behave as a first visit */ }
    return "";
  }
  try { localStorage.removeItem(LEGACY_KEY); } catch (e) { /* ignore */ }

  function prefixOf(pathname) {
    if (pathname === "/in" || pathname.indexOf("/in/") === 0) return "in";
    if (pathname === "/us" || pathname.indexOf("/us/") === 0) return "us";
    if (pathname === "/uk" || pathname.indexOf("/uk/") === 0) return "uk";
    return "";
  }

  function restPath(pathname) {
    var cur = prefixOf(pathname);
    var rest = cur ? pathname.slice(("/" + cur).length) : pathname;
    return rest || "/";
  }

  function valid(region) {
    return region === "in" || region === "us" || region === "uk";
  }

  function isBot() {
    return /bot|crawl|spider|slurp|facebookexternalhit|preview|lighthouse|pagespeed|bingpreview|wget|curl|semrush|ahrefs|duckduck/i.test(navigator.userAgent || "");
  }

  // Navigate to this page on another site variant: "in"/"uk"/"us", or "" for the unprefixed site.
  // Drops a ?region= override from the URL. Returns true when it navigates.
  function goTo(prefix) {
    var params = new URLSearchParams(location.search);
    var hadOverride = params.has("region");
    params.delete("region");
    var q = params.toString();
    var rest = restPath(location.pathname);
    var path = prefix ? PREFIX[prefix] + (rest === "/" ? "/" : rest) : rest;
    var dest = path + (q ? "?" + q : "") + location.hash;
    if (path !== location.pathname || hadOverride) {
      location.replace(dest);
      return true;
    }
    return false;
  }

  // The IN/US/UK switcher: a choice for the rest of this visit.
  document.addEventListener("click", function (e) {
    var el = e.target && e.target.closest && e.target.closest("[data-set-region]");
    if (!el) return;
    var region = el.getAttribute("data-set-region");
    if (valid(region)) session("set", CHOICE_KEY, region);
  });

  var current = prefixOf(location.pathname);
  var params = new URLSearchParams(location.search);
  var forced = (params.get("region") || "").toLowerCase();
  if (forced === "gb") forced = "uk";
  if (valid(forced)) {
    session("set", CHOICE_KEY, forced);
    if (goTo(forced)) return;
  }

  var choice = session("get", CHOICE_KEY);
  if (valid(choice)) {
    // A choice made this visit: follow it from the unprefixed site, never away from a prefixed page.
    if (!current && choice !== "us") goTo(choice);
    return;
  }

  if (isBot()) return;

  var external = true;
  try { external = !document.referrer || new URL(document.referrer).origin !== location.origin; } catch (e) { external = true; }
  // Inside the site, prefixed pages are where the visitor already is (or chose to be).
  if (current && !external) return;

  // The variant for a detected region: "in", "uk", "" (unprefixed: US) or null (no change).
  function apply(region) {
    if (region === "gb") region = "uk";
    if (!valid(region)) return;
    var target = region === "us" ? "" : region;
    if (!current) {
      if (target) goTo(target);
      return;
    }
    if (current === region) return;            // already on the right variant
    if (region === "us") goTo("");             // /in/ or /uk/ page for a US visitor: the US-style site
    else goTo(target);
  }

  function fallbackRegion() {
    var tz = "";
    try { tz = Intl.DateTimeFormat().resolvedOptions().timeZone || ""; } catch (e) { tz = ""; }
    var langs = [];
    try {
      langs = (navigator.languages && navigator.languages.length ? navigator.languages : [navigator.language]).map(function (l) { return (l || "").toLowerCase(); });
    } catch (e) { langs = []; }
    if (tz === "Asia/Kolkata" || tz === "Asia/Calcutta" || langs.some(function (l) { return l === "en-in" || /^(hi|ta|te|ml|kn|mr|bn|gu|pa|or)(-|$)/.test(l); })) return "in";
    if (tz === "Europe/London" || langs.some(function (l) { return l === "en-gb"; })) return "uk";
    if (/^America\//.test(tz)) return "us";
    return "";
  }

  var cached = session("get", DETECTED_KEY);
  if (cached) {
    apply(cached === "none" ? "" : cached);
    return;
  }

  var done = false;
  function finish(region, remember) {
    if (done) return;
    done = true;
    if (remember) session("set", DETECTED_KEY, region || "none");
    apply(region);
  }
  var controller = typeof AbortController === "function" ? new AbortController() : null;
  var timer = setTimeout(function () {
    if (controller) try { controller.abort(); } catch (e) { /* ignore */ }
    finish(fallbackRegion(), false);  // not remembered: the next page tries the IP lookup again
  }, GEO_TIMEOUT_MS);
  var opts = { headers: { "Accept": "application/json" }, credentials: "same-origin" };
  if (controller) opts.signal = controller.signal;
  fetch("/api/geo", opts).then(function (r) { return r.ok ? r.json() : {}; }).then(function (j) {
    clearTimeout(timer);
    var region = (j && j.region) ? String(j.region).toLowerCase() : "";
    if (valid(region) || region === "gb") finish(region, true);
    else if (j && j.country) finish("", true);   // a country without its own variant: no change
    else finish(fallbackRegion(), false);        // lookup gave no answer: use hints
  }).catch(function () {
    clearTimeout(timer);
    finish(fallbackRegion(), false);
  });
})();
