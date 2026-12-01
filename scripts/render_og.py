#!/usr/bin/env python3
"""Render the Open Graph share images from scripts/og.html, one per audience.

  python scripts/render_og.py            # needs `pip install playwright` and a local Chrome/Chromium
  CHROME=/path/to/chrome python scripts/render_og.py

og-image.png is the region-neutral image used by /, /us/ and /uk/ pages; og-image-in.png is used only by
/in/ pages (including the India blog). The India-specific wording (Hindi, ASCI) must stay in the IN variant —
scripts/test_regions.py checks VARIANTS and the built pages.
"""
from __future__ import annotations

import html
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "scripts" / "og.html"
IMG = ROOT / "src" / "static" / "assets" / "img"

VARIANTS = {
    "og-image.png": ["YouTube + Instagram + TikTok", "Ad-disclosure checks", "Repost matching", "Timestamped fixes"],
    "og-image-in.png": ["YouTube + Instagram", "Hindi + English", "ASCI disclosure check", "Timestamped fixes"],
}
CHROME_CANDIDATES = [
    os.environ.get("CHROME", ""),
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
]


def page_html(tags: list[str]) -> str:
    spans = "".join(f'<span class="tag">{html.escape(t)}</span>' for t in tags)
    return TEMPLATE.read_text(encoding="utf-8").replace("{{tags}}", spans)


def main() -> None:
    from playwright.sync_api import sync_playwright

    chrome = next((c for c in CHROME_CANDIDATES if c and Path(c).is_file()), None)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=chrome) if chrome else p.chromium.launch()
        page = browser.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
        for name, tags in VARIANTS.items():
            page.set_content(page_html(tags), wait_until="load")
            overflow = page.evaluate("document.querySelector('.tags').scrollWidth > 1040")
            if overflow:
                raise SystemExit(f"{name}: tags overflow the 1200px card")
            page.screenshot(path=str(IMG / name), clip={"x": 0, "y": 0, "width": 1200, "height": 630})
            print("wrote", (IMG / name).relative_to(ROOT))
        browser.close()


if __name__ == "__main__":
    main()
