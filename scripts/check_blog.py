"""Headless checks for staged blog pages: desktop + mobile full-page screenshots, console/CSP errors,
horizontal overflow, JSON-LD parse, internal links resolve, no region redirect.
Usage: .venv-lead/bin/python scripts/check_blog.py [base_url]   (serve public/ first, e.g. Caddy with scripts/Caddyfile.local)"""
import json
import sys
from pathlib import Path
from urllib.request import urlopen
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080"
OUT = Path(__file__).resolve().parent.parent / "screenshots"
OUT.mkdir(exist_ok=True)
PAGES = {"blog-asci-article": "/in/blog/asci-influencer-guidelines-checklist", "blog-asci-index": "/in/blog"}
problems = []

with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome")
    for label, vp in (("desktop", {"width": 1440, "height": 900}), ("mobile", {"width": 390, "height": 844})):
        # Indian timezone + no stored region: proves region.js is not loaded / no region bounce
        ctx = b.new_context(viewport=vp, device_scale_factor=1 if label == "desktop" else 2, timezone_id="Asia/Kolkata", locale="en-IN")
        page = ctx.new_page()
        errs = []
        page.on("console", lambda m: errs.append(m.text) if m.type in ("error", "warning") else None)
        page.on("pageerror", lambda e: errs.append(str(e)))
        for name, path in PAGES.items():
            page.goto(BASE + path, wait_until="networkidle")
            page.wait_for_timeout(1200)
            if not page.url.rstrip("/").endswith(path):
                problems.append(f"{label} {path}: redirected to {page.url}")
            if page.evaluate("document.documentElement.scrollWidth") > vp["width"] + 1:
                problems.append(f"{label} {path}: horizontal overflow")
            for raw in page.eval_on_selector_all('script[type="application/ld+json"]', "els => els.map(e => e.textContent)"):
                try:
                    json.loads(raw)
                except Exception as e:  # noqa: BLE001
                    problems.append(f"{path}: bad JSON-LD {e}")
            if label == "desktop":
                for href in set(page.eval_on_selector_all("a[href^='/']", "els => els.map(e => e.getAttribute('href'))")):
                    try:
                        code = urlopen(BASE + href.split("#")[0]).status
                    except Exception as e:  # noqa: BLE001
                        code = str(e)
                    if code != 200:
                        problems.append(f"{path}: link {href} -> {code}")
            page.screenshot(path=str(OUT / f"{name}-{label}.png"), full_page=True)
        if label == "desktop":
            page.goto(BASE + PAGES["blog-asci-article"], wait_until="networkidle")
            page.screenshot(path=str(OUT / "blog-asci-article-desktop-above-fold.png"))
        problems += [f"{label} console: {e}" for e in errs]
        ctx.close()
    b.close()

print("\n".join(problems) if problems else "OK: no problems")
