#!/usr/bin/env python3
"""Offline link + sitemap check for the built site (no server needed).

  python scripts/check_links.py [public_dir]

Resolves every root-relative href/src the way the Caddy configs do (file, file.html, dir/index.html), checks
that every sitemap <loc> resolves and is the canonical URL of its page, and that hreflang alternates resolve.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import urlparse

PUBLIC = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "public"


def resolve(path: str) -> Path | None:
    path = path.split("#")[0].split("?")[0]
    f = PUBLIC / path.lstrip("/")
    for cand in (f, Path(str(f) + ".html"), f / "index.html"):
        if cand.is_file():
            return cand
    return None


def main() -> int:
    problems: list[str] = []
    for page in sorted(PUBLIC.rglob("*.html")):
        rel = page.relative_to(PUBLIC).as_posix()
        text = page.read_text(encoding="utf-8")
        for url in re.findall(r'(?:href|src)="(/[^"]*)"', text):
            if not url.startswith("//") and resolve(url) is None:
                problems.append(f"{rel}: broken link {url}")
        for url in re.findall(r'<link rel="(?:canonical|alternate)"[^>]*href="([^"]+)"', text):
            if resolve(urlparse(url).path or "/") is None:
                problems.append(f"{rel}: canonical/alternate does not resolve: {url}")
    sitemap = (PUBLIC / "sitemap.xml").read_text(encoding="utf-8")
    locs = re.findall(r"<loc>([^<]+)</loc>", sitemap)
    for loc in locs:
        target = resolve(urlparse(loc).path or "/")
        if target is None:
            problems.append(f"sitemap: {loc} does not resolve")
            continue
        text = target.read_text(encoding="utf-8")
        canon = re.search(r'<link rel="canonical" href="([^"]+)"', text)
        if not canon or canon.group(1) != loc:
            problems.append(f"sitemap: {loc} is not the canonical URL of its page ({canon and canon.group(1)})")
        if re.search(r'<meta name="robots" content="noindex', text):
            problems.append(f"sitemap: {loc} is noindex")
    for alt in re.findall(r'<xhtml:link[^>]*href="([^"]+)"', sitemap):
        if resolve(urlparse(alt).path or "/") is None:
            problems.append(f"sitemap: alternate {alt} does not resolve")
    if problems:
        print("FAIL")
        print("\n".join(" - " + p for p in problems))
        return 1
    print(f"ok: links, canonicals and {len(locs)} sitemap URLs resolve")
    return 0


if __name__ == "__main__":
    sys.exit(main())
