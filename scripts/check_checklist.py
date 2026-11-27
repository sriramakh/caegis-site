"""Headless checks for the lead-magnet pages: screenshots, console/CSP errors, mobile overflow,
a real JS submit (download panel + PDF reachable) and the no-JS fallback (API redirect -> thanks page).
Usage: .venv-lead/bin/python scripts/check_checklist.py [base_url]   (run scripts/serve-local.sh first)"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080"
OUT = Path(__file__).resolve().parent.parent / "screenshots"
OUT.mkdir(exist_ok=True)
PAGES = {"checklist": "/checklist", "checklist-in": "/in/checklist", "checklist-us": "/us/checklist", "checklist-uk": "/uk/checklist"}
problems = []

with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome")
    for label, vp in (("desktop", {"width": 1440, "height": 900}), ("mobile", {"width": 390, "height": 844})):
        ctx = b.new_context(viewport=vp, device_scale_factor=1 if label == "desktop" else 2)
        page = ctx.new_page()
        errs = []
        page.on("console", lambda m: errs.append(m.text) if m.type in ("error", "warning") else None)
        page.on("pageerror", lambda e: errs.append(str(e)))
        for name, path in PAGES.items():
            if name == "checklist":
                page.goto(BASE + path + "?region=us", wait_until="networkidle")  # pin region so geo/timezone can't redirect
            page.goto(BASE + path, wait_until="networkidle")
            if page.evaluate("document.documentElement.scrollWidth") > vp["width"] + 1:
                problems.append(f"{label} {path}: horizontal overflow")
            page.screenshot(path=str(OUT / (f"{name}.png" if label == "desktop" else f"{name}-mobile.png")), full_page=True)
        problems += [f"{label} console: {e}" for e in errs]
        ctx.close()

    # JS flow on the UK page
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    page = ctx.new_page()
    page.goto(BASE + "/uk/checklist", wait_until="networkidle")
    page.click("[data-checklist-form] button[type=submit]")
    if "fix the highlighted" not in page.inner_text("[data-checklist-form] [data-form-status]"):
        problems.append("checklist validation message missing")
    page.screenshot(path=str(OUT / "checklist-uk-validation.png"))
    page.fill("#c-email", "uk-test@agency.example")
    page.fill("#c-company", "Test Agency Ltd")
    assert page.input_value("#c-edition") == "uk"
    page.check("#c-consent")
    page.click("[data-checklist-form] button[type=submit]")
    page.wait_for_selector("[data-download-panel]:not([hidden])", timeout=8000)
    href = page.get_attribute("[data-download-link]", "href")
    page.screenshot(path=str(OUT / "checklist-uk-submitted.png"))
    r = page.request.get(BASE + href)
    if r.status != 200 or not r.body().startswith(b"%PDF"):
        problems.append(f"download {href}: {r.status}")
    print("JS submit ok, download:", href, r.headers.get("content-type"))
    ctx.close()

    # No-JS fallback on the India page: plain POST -> 303 -> /in/checklist-thanks
    ctx = b.new_context(viewport={"width": 1280, "height": 900}, java_script_enabled=False)
    page = ctx.new_page()
    page.goto(BASE + "/in/checklist")
    page.fill("#c-email", "in-nojs@agency.example")
    page.check("#c-consent")
    page.click("[data-checklist-form] button[type=submit]")
    page.wait_for_load_state("load")
    if not page.url.endswith("/in/checklist-thanks"):
        problems.append(f"no-JS fallback landed on {page.url}")
    page.screenshot(path=str(OUT / "checklist-in-thanks-nojs.png"), full_page=True)
    print("no-JS fallback ->", page.url)
    ctx.close()
    b.close()

print("PROBLEMS:" if problems else "no problems found", *problems, sep="\n  ")
