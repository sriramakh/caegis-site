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
Each post is rendered once, for the market its path names:
  /in/blog/<slug>  India article: India header/footer copy, en-IN hreflang, India OG image.
  /blog/<slug>     US/UK (global) article: default-region copy, hreflang en-US, en-GB and x-default.
Both are written as <path>/index.html without region.js. Both indexes (/blog and /in/blog) are generated from
the published posts, newest first, and the header and footer link to a market's blog only once it has a published
post (so US/UK pages never link to the India blog). A post's sitemap <lastmod> is its "date_modified" (or
"date_published"); every other page uses the build date. An optional <!--head ... -->
block after the meta comment goes into <head>. Pages with "draft": true are skipped unless
BUILD_DRAFTS=1, are rendered noindex,nofollow, and are never added to sitemap.xml.

After rendering, the build fails if a page outside /in/ mentions India-only content (check_regional).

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
        # data-domains: local and staging builds of the same pages never send events.
        return (f'<script defer data-website-id="{html.escape(ANALYTICS_SITE_ID, quote=True)}" '
                f'data-domains="{html.escape(ANALYTICS_DOMAIN, quote=True)}" src="{src}"></script>')
    raise SystemExit(f"Unknown ANALYTICS_PROVIDER {ANALYTICS_PROVIDER!r}")


# India-only content: allowed only under /in/. hreflang alternates in <head> are exempt (search engines need the
# full, reciprocal set); the legal pages may name India as the operator's country and governing law.
INDIA_TERMS = re.compile(
    r"\bIndian?\b|Hindi|Hinglish|Devanagari|Tamil|Telugu|Malayalam|Kannada|[\u0900-\u0DFF]|\bASCI\b|\bCCPA\b|\bSEBI\b"
    r"|₹|\bINR\b|\blakh\b|\bcrore\b|href=\"(?:https?://[^\"/]*)?/in(?:/|\")"
)
LEGAL_PAGES = {"privacy.html", "terms.html"}
HREFLANG_LINK_RE = re.compile(r'<link rel="alternate" hreflang="[^"]+" href="[^"]+">')


def check_regional(out_dir: Path) -> None:
    """Fail the build if a page outside /in/ mentions India, Indian languages, ASCI, INR or links to /in/."""
    problems = []
    for page in sorted(out_dir.rglob("*.html")):
        rel = page.relative_to(out_dir).as_posix()
        if rel.startswith("in/"):
            continue
        text = HREFLANG_LINK_RE.sub("", page.read_text(encoding=ENC))
        for m in INDIA_TERMS.finditer(text):
            if page.name in LEGAL_PAGES and m.group(0) in ("India", "Indian"):
                continue
            ctx = text[max(0, m.start() - 60): m.end() + 40].replace("\n", " ")
            problems.append(f"{rel}: {m.group(0)!r} in …{ctx}…")
            break
    if problems:
        raise SystemExit("India-only content outside /in/:\n  " + "\n  ".join(problems))


def _switch_in(region: str, href: str) -> str:
    """The IN region link: shown only on India pages."""
    if region != "in":
        return ""
    return f'          <a href="{href}" hreflang="en-IN" lang="en" data-set-region="in" aria-current="true">IN</a>\n'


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


# Where a blog post lives decides its market: /in/blog -> India, /blog -> US and UK (global).
GLOBAL_BLOG_HREFLANG = ("en-US", "en-GB", "x-default")


def _blog_region(path: str) -> str:
    if path == "/in/blog" or path.startswith("/in/blog/"):
        return BLOG_REGION
    if path == "/blog" or path.startswith("/blog/"):
        return "default"
    raise SystemExit(f"blog path {path!r} must live under /in/blog (India) or /blog (US and UK)")


def _blog_alternates(region: str, path: str) -> list[tuple[str, str]]:
    url = SITE_URL + path
    if region == BLOG_REGION:
        return [(HREFLANG[region], url)]
    return [(lang, url) for lang in GLOBAL_BLOG_HREFLANG]


BLOG_INDEX = {
    "in": {
        "path": "/in/blog", "lang": "en-IN", "kicker": "India · ASCI &amp; CCPA",
        "title": "Blog — Caegis India",
        "description": "Practical guides and news analysis for creators and agencies on ad-disclosure rules in India: ASCI influencer guidelines, CCPA endorsement rules and pre-publish checklists.",
        "lead": "Plain-English guides and news analysis for creators, agencies and talent managers on getting sponsored posts right before they go live.",
        "checklist": ("/in/checklist", "India disclosure checklist"),
    },
    "default": {
        "path": "/blog", "lang": "en", "kicker": "US &amp; UK · FTC, ASA &amp; CMA",
        "title": "Blog — Caegis",
        "description": "Practical guides and news analysis for creators and agencies on ad-disclosure rules in the US and the UK: FTC, ASA, CMA and platform policies.",
        "lead": "Plain-English guides and news analysis for creators, agencies and brand teams on getting sponsored posts right before they go live.",
        "checklist": ("/checklist", "disclosure checklist"),
    },
}


def _human_date(iso: str) -> str:
    try:
        d = dt.date.fromisoformat(iso)
    except ValueError:
        return iso
    return f"{d.day} {d:%B %Y}"


def _blog_index(posts: list[dict], market: str) -> tuple[dict, str, str]:
    """Meta, <head> JSON-LD and body of a market's blog index: its published posts, newest first."""
    cfg = BLOG_INDEX[market]
    posts = sorted(posts, key=lambda p: (p.get("date_published", ""), p["path"]), reverse=True)

    def e(v) -> str:
        return html.escape(str(v), quote=True)

    cards = []
    for p in posts:
        date = p.get("date_published", "")
        meta_line = f'By {e(p.get("author", "Srirama (Caegis)"))}' + (
            f' · <time datetime="{e(date)}">{_human_date(date)}</time>' if date else "")
        cards.append(
            '          <li class="card post-card">\n'
            f'            <p class="kicker">{p.get("kicker") or cfg["kicker"]}</p>\n'
            f'            <h2><a href="{e(p["path"])}">{e(p.get("h1") or p["title"])}</a></h2>\n'
            f'            <p>{e(p.get("lead") or p["description"])}</p>\n'
            f'            <p class="post-meta">{meta_line}</p>\n'
            "          </li>"
        )
    ld = {
        "@context": "https://schema.org", "@type": "Blog", "name": "Caegis blog",
        "url": "{{site_url}}" + cfg["path"], "inLanguage": cfg["lang"],
        "publisher": {"@type": "Organization", "name": "Caegis", "url": "{{site_url}}/"},
        "blogPost": [
            {"@type": "BlogPosting", "headline": p.get("h1") or p["title"], "url": "{{site_url}}" + p["path"],
             "datePublished": p.get("date_published", "")}
            for p in posts[:50]
        ],
    }
    head = f'  <script type="application/ld+json">{json.dumps(ld, ensure_ascii=False, separators=(",", ":"))}</script>'
    body = f"""
    <section class="page-hero" aria-labelledby="blog-title">
      <div class="hero-grid-bg" aria-hidden="true"></div>
      <div class="container narrow center">
        <p class="kicker">{cfg["kicker"]}</p>
        <h1 id="blog-title">Blog</h1>
        <p class="lead">{cfg["lead"]}</p>
      </div>
    </section>

    <section class="section pt-0" aria-label="Articles">
      <div class="container prose">
        <ul class="post-list" role="list">
{chr(10).join(cards)}
        </ul>
        <p class="muted small">Want the short version? Get the free <a href="{cfg["checklist"][0]}">{cfg["checklist"][1]}</a> (PDF).</p>
      </div>
    </section>
"""
    meta = {"title": cfg["title"], "description": cfg["description"], "path": cfg["path"], "priority": "0.6",
            "body_class": "page-blog",
            "date_modified": max((p.get("date_modified") or p.get("date_published") or "") for p in posts) or None}
    return meta, head, body


def published_blog_markets() -> set[str]:
    """Markets ("in", "default") with at least one published post: their pages link to their blog."""
    markets: set[str] = set()
    blog_dir = SRC / "blog"
    if not blog_dir.is_dir():
        return markets
    for page in sorted(blog_dir.glob("*.html")):
        m = META_RE.match(page.read_text(encoding=ENC))
        if not m:
            continue
        meta = json.loads(m.group(1))
        if meta.get("draft", False) or meta["path"] in ("/blog", "/in/blog"):
            continue
        markets.add(_blog_region(meta["path"]))
    return markets


def blog_links(region: str, markets: set[str], current: bool = False) -> dict[str, str]:
    """Header and footer Blog links for a page in `region` (empty until that market has a published post)."""
    market = "in" if region == "in" else "default"
    if market not in markets:
        return {"{{nav_blog_li}}": "", "{{footer_blog_li}}": ""}
    href = BLOG_INDEX[market]["path"]
    cur = ' aria-current="page"' if current else ""
    return {"{{nav_blog_li}}": f'\n          <li><a href="{href}"{cur}>Blog</a></li>',
            "{{footer_blog_li}}": f'<li><a href="{href}">Blog</a></li>'}


def write_blog_feed(out_dir: Path, posts_by_market: dict[str, list[dict]]) -> None:
    """/blog/feed.json: every published article, newest first (JSON Feed 1.1).

    The app's weekly newsletter reads it; "_caegis.market" says which blog an article is on ("in" for
    /in/blog, "global" for the US/UK /blog). Feed readers can use it too.
    """
    items = []
    for market, posts in posts_by_market.items():
        for meta in posts:
            published = meta.get("date_published") or ""
            items.append({
                "id": SITE_URL + meta["path"],
                "url": SITE_URL + meta["path"],
                # Page metadata may hold HTML entities (&amp;); the feed carries plain text.
                "title": html.unescape(meta.get("h1") or meta["title"]),
                "summary": html.unescape(meta.get("lead") or meta["description"]),
                "date_published": published,
                "date_modified": meta.get("date_modified") or published,
                "authors": [{"name": meta.get("author") or "The Caegis team"}],
                "_caegis": {"market": "in" if market == BLOG_REGION else "global", "kicker": html.unescape(meta.get("kicker", ""))},
            })
    items.sort(key=lambda i: (i["date_published"], i["url"]), reverse=True)
    feed = {
        "version": "https://jsonfeed.org/version/1.1",
        "title": "Caegis blog",
        "home_page_url": SITE_URL + "/blog",
        "feed_url": SITE_URL + "/blog/feed.json",
        "description": "Ad disclosure and content rules for creators, brands and agencies.",
        "language": "en",
        "items": items[:60],
    }
    dest = out_dir / "blog" / "feed.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(feed, ensure_ascii=False, indent=1) + "\n", encoding=ENC)


def build_blog(out_dir: Path, layout: str, sitemap: list) -> int:
    """Render src/blog/*.html once each, for the market its path names. Returns renders written."""
    blog_dir = SRC / "blog"
    if not blog_dir.is_dir():
        return 0
    blog_layout = REGION_JS_RE.sub("", layout, count=1)
    written = 0
    posts_by_market: dict[str, list[dict]] = {"in": [], "default": []}
    markets = published_blog_markets()
    pages = []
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
        if path in ("/blog", "/in/blog"):
            raise SystemExit(f"blog/{page.name}: the blog indexes are generated by build.py; delete this page")
        region = _blog_region(path)
        pages.append((page.name, meta, body, head_extra, draft, path, region))
        if not draft:
            posts_by_market[region].append({**meta, "path": path})
    write_blog_feed(out_dir, posts_by_market)
    for market, posts in posts_by_market.items():
        if posts:
            index_meta, index_head, index_body = _blog_index(posts, market)
            pages.append((f"(generated) {index_meta['path']}", index_meta, index_body, index_head, False,
                          index_meta["path"], market))
    for name, meta, body, head_extra, draft, path, region in pages:
        copy = copy_for(region)
        alternates = _blog_alternates(region, path)
        highlight = SWITCHER[region]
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
            "{{region}}": "us" if region == "default" else region,
            "{{prefix}}": PREFIX[region],
            "{{hreflang}}": "\n".join(f'  <link rel="alternate" hreflang="{lang}" href="{url}">' for lang, url in alternates).strip(),
            "{{og_image}}": OG_IMAGE.get(region, OG_IMAGE_DEFAULT),
            "{{og_locale_alts}}": "",
            "{{switch_in}}": _switch_in(region, regional_path("in", "/")),
            "{{alt_us}}": regional_path("us", "/"),
            "{{alt_uk}}": regional_path("uk", "/"),
            "{{curr_us}}": ' aria-current="true"' if highlight == "us" else "",
            "{{curr_uk}}": ' aria-current="true"' if highlight == "uk" else "",
        }
        for key in ("home", "how", "features", "pricing", "faq", "demo", "partners"):
            mapping["{{nav_" + key + "}}"] = ""
        for ck, cv in copy.items():
            mapping["{{c." + ck + "}}"] = cv
        mapping.update(blog_links(region, markets, current=path in ("/blog", "/in/blog")))
        out = _apply(blog_layout.replace("{{content}}", body), mapping, f"blog/{name}")
        dest = out_dir / path.strip("/") / "index.html"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(out, encoding=ENC)
        written += 1
        if not draft and meta.get("sitemap", True):
            lastmod = meta.get("date_modified") or meta.get("date_published") or None
            sitemap.append((path, meta.get("priority", "0.6"), alternates, lastmod))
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
    sitemap: list[tuple] = []  # (path, priority, alternates[, lastmod])
    today = dt.date.today().isoformat()
    pages_written = 0
    markets = published_blog_markets()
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
                "{{switch_in}}": _switch_in(region, regional_path("in", base_path)),
                "{{alt_us}}": regional_path("us", base_path),
                "{{alt_uk}}": regional_path("uk", base_path),
                "{{curr_us}}": ' aria-current="true"' if highlight == "us" else "",
                "{{curr_uk}}": ' aria-current="true"' if highlight == "uk" else "",
            }
            for key in ("home", "how", "features", "pricing", "faq", "demo", "partners"):
                mapping["{{nav_" + key + "}}"] = ' aria-current="page"' if nav == key else ""
            for ck, cv in copy.items():
                mapping["{{c." + ck + "}}"] = cv
            mapping.update(blog_links(region, markets))
            out = layout.replace("{{content}}", body)
            out = _apply(out, mapping, f"{page.name} [{region}]")
            dest = _out_file(out_dir, path)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(out, encoding=ENC)
            pages_written += 1
            if meta.get("sitemap", True):
                alternates = [(HREFLANG[r], SITE_URL + regional_path(r, base_path)) for r in REGIONS]
                sitemap.append((path, meta.get("priority", "0.5"), alternates))
    pages_written += build_blog(out_dir, layout, sitemap)
    # sitemap with hreflang annotations
    url_entries = []
    for path, pr, alternates, *rest in sitemap:
        lastmod = (rest[0] if rest else None) or today
        links = "".join(f'    <xhtml:link rel="alternate" hreflang="{lang}" href="{url}"/>\n' for lang, url in alternates)
        url_entries.append(
            "  <url>\n"
            f"    <loc>{SITE_URL}{path}</loc>\n"
            f"    <lastmod>{lastmod}</lastmod>\n"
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
    check_regional(out_dir)
    print(f"rendered {pages_written} pages")


if __name__ == "__main__":
    build()
