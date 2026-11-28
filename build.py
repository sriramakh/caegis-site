#!/usr/bin/env python3
"""Tiny static-site builder for caegis.club.

  python3 build.py            # writes ./public
  SITE_URL=http://localhost:8080 python3 build.py   # for local previews

Each page in src/pages/*.html starts with a JSON front-matter comment:
  <!--meta {"title": "...", "description": "...", "path": "/pricing", "nav": "pricing"} -->
The page body is wrapped in src/partials/layout.html and rendered once per
region (default / US-style at the root, plus /in/, /us/ and /uk/).
Static files in src/static are copied as-is. Standard library only.

Blog posts live in src/blog/*.html (generated from content/blog/*.md by scripts/render_blog.py).
They are India articles: rendered once (not per region) under /in/blog/, with India copy in the
header/footer, an en-IN hreflang self-reference and the India OG image, written as <path>/index.html,
without region.js. An optional <!--head ... --> block after the meta comment goes into <head>.
Pages with "draft": true are skipped unless BUILD_DRAFTS=1, are rendered noindex,nofollow, and are
never added to sitemap.xml.

The site is rendered into a temporary sibling directory and then swapped into ./public in one step
(an atomic renameat2(RENAME_EXCHANGE) on Linux), so a server rebuild never serves a half-written or
missing public/ directory.
"""
import ctypes
import ctypes.util
import datetime as dt
import html
import json
import os
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
OUT = ROOT / "public"
SITE_URL = os.environ.get("SITE_URL", "https://caegis.club").rstrip("/")
# Optional self-hosted analytics. Leave empty to ship no analytics at all.
#   ANALYTICS_PROVIDER=plausible ANALYTICS_SRC=https://stats.caegis.club/js/script.js
#   ANALYTICS_PROVIDER=umami     ANALYTICS_SRC=https://stats.caegis.club/script.js ANALYTICS_SITE_ID=<uuid>
ANALYTICS_PROVIDER = os.environ.get("ANALYTICS_PROVIDER", "").strip().lower()
ANALYTICS_SRC = os.environ.get("ANALYTICS_SRC", "").strip()
ANALYTICS_SITE_ID = os.environ.get("ANALYTICS_SITE_ID", "").strip()
ANALYTICS_DOMAIN = os.environ.get("ANALYTICS_DOMAIN", "caegis.club").strip()
# Staging only: BUILD_DRAFTS=1 also renders blog pages marked "draft": true (noindex, not in sitemap).
BUILD_DRAFTS = os.environ.get("BUILD_DRAFTS", "").strip() == "1"
BLOG_REGION = "in"
ENC = "utf-8"
OG_IMAGE = {"in": "/assets/img/og-image-in.png"}  # every other region: OG_IMAGE_DEFAULT
OG_IMAGE_DEFAULT = "/assets/img/og-image.png"
BUILD_PREFIX = ".public-build-"

sys.path.insert(0, str(SRC))
from regions import (  # noqa: E402
    HREFLANG,
    LANG,
    LOCALE,
    PREFIX,
    REGIONS,
    SWITCHER,
    copy_for,
    regional_path,
)

META_RE = re.compile(r"^\s*<!--meta\s+(\{.*?\})\s*-->\s*", re.S)
HEAD_RE = re.compile(r"^\s*<!--head\n(.*?)\n-->\s*\n", re.S)
REGION_JS_RE = re.compile(r"^\s*<script src=\"/assets/js/region\.js[^\n]*</script>\n", re.M)
TOKEN_RE = re.compile(r"\{\{[a-z0-9_.]+\}\}")
PAGE_META_KEYS = {
    "/": ("meta_title_home", "meta_desc_home"),
    "/pricing": ("meta_title_pricing", "meta_desc_pricing"),
    "/demo": ("meta_title_demo", "meta_desc_demo"),
    "/checklist": ("meta_title_checklist", "meta_desc_checklist"),
}


def analytics_tag() -> str:
    if not ANALYTICS_SRC:
        return "<!-- analytics: disabled (set ANALYTICS_PROVIDER/ANALYTICS_SRC at build time) -->"
    src = html.escape(ANALYTICS_SRC, quote=True)
    if ANALYTICS_PROVIDER == "plausible":
        return f'<script defer data-domain="{html.escape(ANALYTICS_DOMAIN, quote=True)}" src="{src}"></script>'
    if ANALYTICS_PROVIDER == "umami":
        return f'<script defer data-website-id="{html.escape(ANALYTICS_SITE_ID, quote=True)}" src="{src}"></script>'
    raise SystemExit(f"Unknown ANALYTICS_PROVIDER {ANALYTICS_PROVIDER!r}")


def _out_file(out: Path, path: str) -> Path:
    if path == "/":
        return out / "index.html"
    relative = path.strip("/")
    dest = out / relative
    if path.endswith("/"):
        dest.mkdir(parents=True, exist_ok=True)
        return dest / "index.html"
    dest.parent.mkdir(parents=True, exist_ok=True)
    return dest.with_suffix(".html") if dest.suffix != ".html" else dest


def _hreflang_tags(page_path: str) -> str:
    lines = []
    for region in REGIONS:
        href = SITE_URL + regional_path(region, page_path)
        lines.append(f'  <link rel="alternate" hreflang="{HREFLANG[region]}" href="{href}">')
    return "\n".join(lines)


def _og_locale_alts(current: str) -> str:
    alts = []
    for region, loc in LOCALE.items():
        if loc != current and region != "default":
            alts.append(f'  <meta property="og:locale:alternate" content="{loc}">')
    # unique
    seen = set()
    out = []
    for a in alts:
        if a not in seen:
            seen.add(a)
            out.append(a)
    return "\n".join(out)


def _apply(text: str, mapping: dict[str, str], page_name: str) -> str:
    for k, v in mapping.items():
        text = text.replace(k, v)
    leftovers = TOKEN_RE.findall(text)
    if leftovers:
        raise SystemExit(f"{page_name}: unreplaced {leftovers}")
    return text


def build_blog(out_dir: Path, layout: str, sitemap: list) -> int:
    """Render src/blog/*.html once each (India header/footer copy). Returns renders written."""
    blog_dir = SRC / "blog"
    if not blog_dir.is_dir():
        return 0
    blog_layout = REGION_JS_RE.sub("", layout, count=1)
    region = BLOG_REGION
    copy = copy_for(region)
    written = 0
    for page in sorted(blog_dir.glob("*.html")):
        raw = page.read_text(encoding=ENC)
        m = META_RE.match(raw)
        if not m:
            raise SystemExit(f"blog/{page.name}: missing <!--meta {{...}} --> header")
        meta = json.loads(m.group(1))
        body = raw[m.end():]
        head_extra = ""
        hm = HEAD_RE.match(body)
        if hm:
            head_extra = hm.group(1)
            body = body[hm.end():]
        draft = bool(meta.get("draft", False))
        if draft and not BUILD_DRAFTS:
            print(f"skipping draft blog/{page.name} (set BUILD_DRAFTS=1 to stage it)")
            continue
        path = meta["path"]
        if not path.startswith(PREFIX[BLOG_REGION] + "/blog"):
            raise SystemExit(f"blog/{page.name}: path {path!r} must live under {PREFIX[BLOG_REGION]}/blog")
        mapping = {
            "{{title}}": html.escape(meta["title"]),
            "{{description}}": html.escape(meta["description"], quote=True),
            "{{canonical}}": SITE_URL + path,
            "{{site_url}}": SITE_URL,
            "{{robots}}": "noindex,nofollow" if draft else meta.get("robots", "index,follow"),
            "{{og_type}}": meta.get("og_type", "website"),
            "{{analytics}}": analytics_tag(),
            "{{year}}": str(dt.date.today().year),
            "{{body_class}}": meta.get("body_class", ""),
            "{{jsonld}}": head_extra.strip().replace("{{site_url}}", SITE_URL),
            "{{lang}}": LANG[region],
            "{{locale}}": LOCALE[region],
            "{{region}}": region,
            "{{prefix}}": PREFIX[region],
            "{{hreflang}}": f'<link rel="alternate" hreflang="{HREFLANG[region]}" href="{SITE_URL + path}">',
            "{{og_image}}": OG_IMAGE.get(region, OG_IMAGE_DEFAULT),
            "{{og_locale_alts}}": "",
            "{{alt_in}}": regional_path("in", "/"),
            "{{alt_us}}": regional_path("us", "/"),
            "{{alt_uk}}": regional_path("uk", "/"),
            "{{curr_in}}": ' aria-current="true"',
            "{{curr_us}}": "",
            "{{curr_uk}}": "",
        }
        for key in ("home", "how", "features", "pricing", "faq", "demo"):
            mapping["{{nav_" + key + "}}"] = ""
        for ck, cv in copy.items():
            mapping["{{c." + ck + "}}"] = cv
        out = _apply(blog_layout.replace("{{content}}", body), mapping, f"blog/{page.name}")
        dest = out_dir / path.strip("/") / "index.html"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(out, encoding=ENC)
        written += 1
        if not draft and meta.get("sitemap", True):
            sitemap.append((path, meta.get("priority", "0.6"), None))
    return written


def _renameat2_exchange(a: Path, b: Path) -> bool:
    """Atomically swap two directories (Linux renameat2 RENAME_EXCHANGE). False if unsupported."""
    if not sys.platform.startswith("linux"):
        return False
    try:
        libc = ctypes.CDLL(ctypes.util.find_library("c") or None, use_errno=True)
        fn = libc.renameat2
    except (OSError, AttributeError):
        return False
    fn.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
    at_fdcwd, rename_exchange = -100, 2
    return fn(at_fdcwd, os.fsencode(a), at_fdcwd, os.fsencode(b), rename_exchange) == 0


def _swap_into_place(new: Path, out: Path) -> None:
    if not out.exists():
        os.replace(new, out)
        return
    if _renameat2_exchange(new, out):
        shutil.rmtree(new)  # `new` now holds the previous build
        return
    # Fallback (Windows/macOS/old kernels): two renames, so the gap is microseconds, not the whole build.
    old = out.with_name(f"{BUILD_PREFIX}old-{os.getpid()}")
    os.replace(out, old)
    os.replace(new, out)
    shutil.rmtree(old, ignore_errors=True)


def build() -> None:
    for stale in ROOT.glob(BUILD_PREFIX + "*"):  # leftovers from an interrupted build
        shutil.rmtree(stale, ignore_errors=True)
    work = ROOT / f"{BUILD_PREFIX}{os.getpid()}"
    try:
        render(work)
        _swap_into_place(work, OUT)
    finally:
        if work.exists():
            shutil.rmtree(work, ignore_errors=True)
    html_count = len(list(OUT.rglob("*.html")))
    print(f"built {html_count} pages -> {OUT} (SITE_URL={SITE_URL})")


def render(out_dir: Path) -> None:
    layout = (SRC / "partials" / "layout.html").read_text(encoding=ENC)
    shutil.copytree(SRC / "static", out_dir)
    sitemap: list[tuple[str, str, str | None]] = []
    today = dt.date.today().isoformat()
    pages_written = 0
    for page in sorted((SRC / "pages").glob("*.html")):
        raw = page.read_text(encoding=ENC)
        m = META_RE.match(raw)
        if not m:
            raise SystemExit(f"{page.name}: missing <!--meta {{...}} --> header")
        meta = json.loads(m.group(1))
        body = raw[m.end():]
        base_path = meta["path"]
        nav = meta.get("nav", "")
        for region in REGIONS:
            copy = copy_for(region)
            title = meta["title"]
            description = meta["description"]
            keys = PAGE_META_KEYS.get(base_path)
            if keys:
                title = copy[keys[0]]
                description = copy[keys[1]]
            path = regional_path(region, base_path)
            highlight = SWITCHER[region]
            mapping = {
                "{{title}}": html.escape(title),
                "{{description}}": html.escape(description, quote=True),
                "{{canonical}}": SITE_URL + path,
                "{{site_url}}": SITE_URL,
                "{{robots}}": meta.get("robots", "index,follow"),
                "{{og_type}}": meta.get("og_type", "website"),
                "{{analytics}}": analytics_tag(),
                "{{year}}": str(dt.date.today().year),
                "{{body_class}}": meta.get("body_class", ""),
                "{{jsonld}}": meta.get("jsonld", ""),
                "{{lang}}": LANG[region],
                "{{locale}}": LOCALE[region],
                "{{region}}": "us" if region == "default" else region,
                "{{prefix}}": PREFIX[region],
                "{{hreflang}}": _hreflang_tags(base_path),
                "{{og_image}}": OG_IMAGE.get(region, OG_IMAGE_DEFAULT),
                "{{og_locale_alts}}": _og_locale_alts(LOCALE[region]),
                "{{alt_in}}": regional_path("in", base_path),
                "{{alt_us}}": regional_path("us", base_path),
                "{{alt_uk}}": regional_path("uk", base_path),
                "{{curr_in}}": ' aria-current="true"' if highlight == "in" else "",
                "{{curr_us}}": ' aria-current="true"' if highlight == "us" else "",
                "{{curr_uk}}": ' aria-current="true"' if highlight == "uk" else "",
            }
            for key in ("home", "how", "features", "pricing", "faq", "demo"):
                mapping["{{nav_" + key + "}}"] = ' aria-current="page"' if nav == key else ""
            for ck, cv in copy.items():
                mapping["{{c." + ck + "}}"] = cv
            out = layout.replace("{{content}}", body)
            out = _apply(out, mapping, f"{page.name} [{region}]")
            dest = _out_file(out_dir, path)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(out, encoding=ENC)
            pages_written += 1
            if meta.get("sitemap", True):
                sitemap.append((path, meta.get("priority", "0.5"), base_path))
    pages_written += build_blog(out_dir, layout, sitemap)
    # sitemap with hreflang annotations
    url_entries = []
    for path, pr, base_path in sitemap:
        links = (f'    <xhtml:link rel="alternate" hreflang="{HREFLANG[BLOG_REGION]}" href="{SITE_URL}{path}"/>\n'
                 if base_path is None else "\n".join(
            f'    <xhtml:link rel="alternate" hreflang="{HREFLANG[r]}" href="{SITE_URL}{regional_path(r, base_path)}"/>'
            for r in REGIONS
        ) + "\n")
        url_entries.append(
            "  <url>\n"
            f"    <loc>{SITE_URL}{path}</loc>\n"
            f"    <lastmod>{today}</lastmod>\n"
            f"    <priority>{pr}</priority>\n"
            f"{links}"
            "  </url>"
        )
    (out_dir / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
        '        xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
        + "\n".join(url_entries)
        + "\n</urlset>\n",
        encoding=ENC,
    )
    (out_dir / "robots.txt").write_text(
        "User-agent: *\nAllow: /\nDisallow: /api/\nDisallow: /downloads/\n\nSitemap: " + SITE_URL + "/sitemap.xml\n",
        encoding=ENC,
    )
    print(f"rendered {pages_written} pages")


if __name__ == "__main__":
    build()
