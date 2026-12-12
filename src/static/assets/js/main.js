/* Caegis site JS: mobile nav, privacy-friendly event hook, lead form, partner codes. No third parties. The only
   cookie is cg_ref, set when someone follows a Caegis Club partner link (privacy policy, section 2). */
(function () {
  "use strict";

  // --- Caegis Club: a ?ref=CODE link remembers the partner for 90 days (last link wins), on caegis.club and
  // app.caegis.club, so a trial or subscription that follows is credited to them. The code leaves the address bar.
  try {
    var params = new URLSearchParams(window.location.search);
    var ref = (params.get("ref") || "").toUpperCase();
    if (/^[A-Z0-9]{4,20}$/.test(ref)) {
      var host = window.location.hostname;
      var domain = /(^|\.)caegis\.club$/.test(host) ? "; domain=caegis.club" : "";
      var secure = window.location.protocol === "https:" ? "; secure" : "";
      document.cookie = "cg_ref=" + ref + "; max-age=" + 90 * 86400 + "; path=/; samesite=lax" + domain + secure;
    }
    if (params.has("ref")) {
      params.delete("ref");
      var rest = params.toString();
      history.replaceState(null, "", window.location.pathname + (rest ? "?" + rest : "") + window.location.hash);
    }
  } catch (e) { /* old browsers: no partner credit from links */ }

  // --- Analytics hook: forwards to self-hosted Umami (or Plausible) when its script is loaded; otherwise a no-op.
  // Campaign tags in the current link (utm_source=email&utm_campaign=agency_in_dec) go with every event, so
  // conversions can be broken down by campaign. Nothing is stored in the browser: no cookies, no storage.
  var UTM_KEYS = ["utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term"];
  function utm() {
    var out = {};
    try {
      var q = new URLSearchParams(window.location.search);
      UTM_KEYS.forEach(function (k) { var v = q.get(k); if (v) out[k] = v.slice(0, 100); });
    } catch (e) { /* old browsers: no campaign tags */ }
    return out;
  }
  function track(name, props) {
    props = Object.assign({ page: window.location.pathname }, utm(), props || {});
    try {
      if (typeof window.plausible === "function") window.plausible(name, props ? { props: props } : undefined);
      else if (window.umami && typeof window.umami.track === "function") window.umami.track(name, props);
    } catch (e) { /* never break the page for analytics */ }
  }
  window.caegisTrack = track;

  // Same rule as EMAIL_RE in lead-api/app.py: RFC 5322 dot-atom local part (so o'brien@ and name+tag@ work)
  // and an LDH domain. Keep the two in sync.
  var EMAIL_RE = /^[A-Za-z0-9!#$%&'*+\/=?^_`{|}~-]+(?:\.[A-Za-z0-9!#$%&'*+\/=?^_`{|}~-]+)*@(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+(?:[A-Za-z]{2,63}|xn--[A-Za-z0-9-]{1,59})$/;
  function validEmail(v) {
    v = (v || "").trim();
    return v.length <= 254 && v.split("@")[0].length <= 64 && EMAIL_RE.test(v);
  }
  // Clicks on [data-track] elements. Pricing buttons and checklist downloads also send one standard event each,
  // so the dashboard has a single count for them whichever button was used (the button name goes in "cta").
  function isPricingCta(name) { return /^cta_.*pric/.test(name); }
  document.addEventListener("click", function (e) {
    var el = e.target.closest && e.target.closest("[data-track]");
    if (!el) return;
    var name = el.getAttribute("data-track");
    if (name === "lead_submit" || name === "checklist_submit") return;  // sent after the server accepts the form
    if (/^cta_trial_/.test(name)) track("trial_cta_click", { cta: name });
    else if (isPricingCta(name)) track("pricing_cta_click", { cta: name });
    else if (name === "checklist_download") track("checklist_download", { file: (el.getAttribute("href") || "").split("/").pop() });
    else if (name === "nav_sign_in") track("app_sign_in_click", { cta: name });
    else track(name);
  });

  // --- Razorpay subscription buttons (/in/pricing). Each widget offers a single plan, but its "Subscribe Now"
  // does nothing until that plan is ticked, so tick it as soon as the widget renders (and again on click, in case
  // the widget re-rendered). Subscribe clicks count as pricing CTA clicks.
  (function () {
    var forms = document.querySelectorAll(".rzp-sub-form");
    if (!forms.length) return;
    function select(form) {
      var radio = form.querySelector('input[name="plan_id"]');
      if (!radio) return false;
      if (!radio.checked) {
        var label = radio.closest("label");
        if (label) label.click(); else radio.click();
      }
      return true;
    }
    Array.prototype.forEach.call(forms, function (form) {
      if (select(form) || !window.MutationObserver) return;
      var obs = new MutationObserver(function () { if (select(form)) obs.disconnect(); });
      obs.observe(form, { childList: true, subtree: true });
      setTimeout(function () { obs.disconnect(); }, 30000);
    });
    document.addEventListener("click", function (e) {
      var btn = e.target.closest && e.target.closest(".rzp-sub-form button");
      if (!btn) return;
      var form = btn.closest(".rzp-sub-form");
      select(form);
      track("pricing_cta_click", { cta: "cta_pricing_creator_subscribe_" + (form.getAttribute("data-plan") || "plan") });
    }, true);
  })();

  // --- Mobile nav
  var toggle = document.querySelector("[data-nav-toggle]");
  var nav = document.querySelector("[data-nav]");
  if (toggle && nav) {
    toggle.addEventListener("click", function () {
      var open = nav.classList.toggle("open");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    });
    nav.addEventListener("click", function (e) {
      if (e.target.closest("a")) { nav.classList.remove("open"); toggle.setAttribute("aria-expanded", "false"); }
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && nav.classList.contains("open")) { nav.classList.remove("open"); toggle.setAttribute("aria-expanded", "false"); toggle.focus(); }
    });
  }

  // --- Checklist lead magnet: email -> lead API -> show the PDF download for the chosen edition
  (function () {
    var cf = document.querySelector("[data-checklist-form]");
    if (!cf || !window.fetch || !window.FormData) return; // without JS the form posts and the API redirects
    var cStatus = cf.querySelector("[data-form-status]");
    var cBtn = cf.querySelector("button[type=submit]");
    var panel = document.querySelector("[data-download-panel]");
    var cParams = new URLSearchParams(window.location.search);
    var cSrc = cf.querySelector("[data-source-page]");
    var cRef = cParams.get("utm_source") || cParams.get("ref");
    if (cSrc && cRef) cSrc.value = window.location.pathname + "?src=" + cRef.slice(0, 60);
    function say(msg, kind) { cStatus.textContent = msg; cStatus.className = "form-status" + (kind ? " " + kind : ""); }
    function clear() {
      cf.querySelectorAll(".field-error").forEach(function (n) { n.remove(); });
      cf.querySelectorAll("[aria-invalid]").forEach(function (n) { n.removeAttribute("aria-invalid"); n.removeAttribute("aria-describedby"); });
    }
    function bad(input, msg) {
      input.setAttribute("aria-invalid", "true");
      var p = document.createElement("p");
      p.className = "field-error"; p.id = input.id + "-err"; p.textContent = msg;
      input.parentNode.appendChild(p);
      input.setAttribute("aria-describedby", p.id);
    }
    cf.addEventListener("submit", function (e) {
      e.preventDefault();
      clear();
      var email = document.getElementById("c-email"), consent = document.getElementById("c-consent");
      var first = null;
      if (!validEmail(email.value)) { bad(email, "Please enter a valid work email."); first = email; }
      if (!consent.checked) { bad(consent, "Please confirm so we can send you the checklist."); first = first || consent; }
      if (first) { first.focus(); say("Please fix the highlighted fields.", "err"); return; }
      var data = {};
      new FormData(cf).forEach(function (v, k) { data[k] = v; });
      cBtn.disabled = true;
      say("Preparing your checklist…");
      fetch(cf.getAttribute("action"), {
        method: "POST",
        headers: { "Content-Type": "application/json", "Accept": "application/json" },
        body: JSON.stringify(data)
      }).then(function (r) {
        return r.json().catch(function () { return {}; }).then(function (j) { return { ok: r.ok, status: r.status, body: j }; });
      }).then(function (res) {
        if (res.ok && res.body && res.body.download) {
          track("checklist_submit", { edition: data.edition || "" });
          var link = panel.querySelector("[data-download-link]");
          link.setAttribute("href", res.body.download);
          cf.hidden = true;
          panel.hidden = false;
          var title = panel.querySelector("[data-download-title]");
          if (title) title.focus();
        } else if (res.status === 429) {
          say("Too many attempts. Please wait a few minutes and try again.", "err");
        } else {
          say((res.body && res.body.error) || "Something went wrong. Please email hello@caegis.club.", "err");
        }
      }).catch(function () {
        say("Network error. Please try again, or email hello@caegis.club.", "err");
      }).then(function () { cBtn.disabled = false; });
    });
  })();

  // --- Lead form
  var form = document.querySelector("[data-lead-form]");
  if (!form) return;
  var status = form.querySelector("[data-form-status]");
  var btn = form.querySelector("button[type=submit]");

  var params = new URLSearchParams(window.location.search);
  var plan = params.get("plan");
  var planSelect = form.querySelector("[data-plan-select]");
  if (plan && planSelect && planSelect.querySelector('option[value="' + plan.replace(/[^a-z]/g, "") + '"]')) planSelect.value = plan;
  var src = form.querySelector("[data-source-page]");
  if (src) {
    var ref = params.get("utm_source") || params.get("ref");
    src.value = window.location.pathname + (ref ? "?src=" + ref.slice(0, 60) : "");
  }

  function setStatus(msg, kind) { status.textContent = msg; status.className = "form-status" + (kind ? " " + kind : ""); }
  function clearErrors() {
    form.querySelectorAll(".field-error").forEach(function (n) { n.remove(); });
    form.querySelectorAll("[aria-invalid]").forEach(function (n) { n.removeAttribute("aria-invalid"); n.removeAttribute("aria-describedby"); });
  }
  function fieldError(input, msg) {
    input.setAttribute("aria-invalid", "true");
    var id = input.id + "-err";
    var p = document.createElement("p");
    p.className = "field-error"; p.id = id; p.textContent = msg;
    (input.type === "checkbox" ? input.parentNode : input.parentNode).appendChild(p);
    input.setAttribute("aria-describedby", id);
  }
  function validate() {
    clearErrors();
    var first = null;
    var checks = [
      ["f-name", function (v) { return v.trim().length >= 2; }, "Please enter your name."],
      ["f-email", validEmail, "Please enter a valid work email."],
      ["f-company", function (v) { return v.trim().length >= 2; }, "Please enter your agency or company."],
      ["f-country", function (v) { return !!v; }, "Please choose a country."]
    ];
    checks.forEach(function (c) {
      var el = document.getElementById(c[0]);
      if (el && !c[1](el.value)) { fieldError(el, el.getAttribute("data-error") || c[2]); first = first || el; }
    });
    var consent = document.getElementById("f-consent");
    if (consent && !consent.checked) { fieldError(consent, "Please confirm so we can contact you."); first = first || consent; }
    if (first) first.focus();
    return !first;
  }

  form.addEventListener("submit", function (e) {
    if (!window.fetch || !window.FormData) return; // plain POST fallback
    e.preventDefault();
    if (!validate()) { setStatus("Please fix the highlighted fields.", "err"); return; }
    var data = {};
    new FormData(form).forEach(function (v, k) {
      if (k === "platforms") { (data[k] = data[k] || []).push(v); } else { data[k] = v; }
    });
    btn.disabled = true;
    setStatus("Sending…");
    fetch(form.getAttribute("action"), {
      method: "POST",
      headers: { "Content-Type": "application/json", "Accept": "application/json" },
      body: JSON.stringify(data)
    }).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (j) { return { ok: r.ok, status: r.status, body: j }; });
    }).then(function (res) {
      if (res.ok) {
        track("lead_submit", { interest: data.interest || "", country: data.country || "" });
        form.reset();
        setStatus("Thanks — we’ve got your request and will reply within two working days.", "ok");
      } else if (res.status === 429) {
        setStatus("Too many attempts. Please wait a minute and try again.", "err");
      } else {
        setStatus((res.body && res.body.error) || "Something went wrong. Please email hello@caegis.club.", "err");
      }
    }).catch(function () {
      setStatus("Network error. Please try again, or email hello@caegis.club.", "err");
    }).then(function () { btn.disabled = false; });
  });
})();
