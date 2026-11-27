"""Headless checks: screenshots, console errors, mobile overflow, and a real in-browser form submit.
Usage: .venv-lead/bin/python scripts/check_site.py [base_url]"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080"
OUT = Path(__file__).resolve().parent.parent / "screenshots"
OUT.mkdir(exist_ok=True)
PAGES = {"home": "/", "pricing": "/pricing", "demo": "/demo", "privacy": "/privacy", "terms": "/terms", "404": "/nope"}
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
            page.goto(BASE + path, wait_until="networkidle")
            sw = page.evaluate("document.documentElement.scrollWidth")
            if sw > vp["width"] + 1:
                problems.append(f"{label} {path}: horizontal overflow {sw}px")
            fname = f"{name}.png" if label == "desktop" else f"{name}-mobile.png"
            if name == "home" and label == "desktop":
                page.screenshot(path=str(OUT / "home.png"), full_page=True)
                page.screenshot(path=str(OUT / "home-above-fold.png"))
            else:
                page.screenshot(path=str(OUT / fname), full_page=True)
        if label == "mobile":
            page.goto(BASE + "/")
            page.click("[data-nav-toggle]")
            page.screenshot(path=str(OUT / "nav-mobile-open.png"))
        problems += [f"{label} console: {e}" for e in errs]
        ctx.close()

    # Form: client-side validation, then a successful submit
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    page = ctx.new_page()
    page.goto(BASE + "/demo?plan=pro")
    assert page.input_value("#f-interest") == "pro", "plan prefill failed"
    page.click("button[type=submit]")
    if "fix the highlighted" not in page.inner_text("[data-form-status]"):
        problems.append("validation message missing")
    page.fill("#f-name", "Browser Test")
    page.fill("#f-email", "browser@test.example.com")
    page.fill("#f-company", "Test Agency")
    page.select_option("#f-country", "US")
    page.check("input[value=youtube]")
    page.check("#f-consent")
    page.click("button[type=submit]")
    page.wait_for_function("document.querySelector('[data-form-status]').classList.contains('ok') || document.querySelector('[data-form-status]').classList.contains('err')")
    status = page.inner_text("[data-form-status]")
    page.screenshot(path=str(OUT / "demo-submitted.png"))
    if "Thanks" not in status:
        problems.append(f"form submit failed: {status}")
    print("form status:", status)
    b.close()

print("screenshots:", sorted(x.name for x in OUT.glob("*.png")))
print("PROBLEMS:" if problems else "no problems found", *problems, sep="\n  ")
