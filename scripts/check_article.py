#!/usr/bin/env python3
"""Check a blog article's Markdown before it is published (used by the daily article job, see content/blog/DAILY.md).

  python scripts/check_article.py content/blog/<slug>.md [--today YYYY-MM-DD]

Fails (exit 1) with a list of problems. Checks: front matter, slug/path/market, length and structure, sources,
internal links, the site's claim rules (no "compliant", "guaranteed" ...), regional rules (US/UK articles never
mention India-only content; India articles never mention TikTok) and that the slug and headline are new.
Standard library only.
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content" / "blog"

REQUIRED = ("slug", "path", "status", "meta_title", "meta_description", "h1", "lead", "author",
            "date_published", "date_reviewed", "topic_type")
# Over-claims the site never makes (README: "Content rules"), plus wording retired by test_regions.py.
OVERCLAIM = re.compile(
    r"\b(?:fully |100% )?compliant\b|\bcompliance guaranteed\b|\bguarantee[sd]?\b|\b100 ?%|\bnever (?:get )?(?:banned|flagged|struck)\b"
    r"|\blegal(?:ly)? approv|\bapproved by (?:the )?(?:FTC|ASA|CMA|ASCI)\b|FTC[- ]compliant|ASA[- ]approved|CAP[- ]approved"
    r"|\bcomplete (?:FTC|CAP|ASA|rule) (?:rule )?library|\bfull (?:FTC|CAP) rule library|covers all (?:the )?rules"
    r"|rolling out|being aligned|coming soon|not in the rule library yet|\bReady to post\b",
    re.I,
)
INDIA_ONLY = re.compile(
    r"\bIndian?\b|Hindi|Hinglish|Devanagari|Tamil|Telugu|Malayalam|Kannada|[ऀ-෿]|\bASCI\b|\bCCPA\b|\bSEBI\b"
    r"|₹|\bINR\b|\blakh\b|\bcrore\b|\bGST\b|/in/"
)
TIKTOK = re.compile(r"tik ?tok", re.I)
LINK = re.compile(r"\]\((https?://[^)\s]+|/[^)\s]*)\)")


def front_matter(text: str) -> tuple[dict, str]:
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return {}, text
    meta = {}
    for line in m.group(1).splitlines():
        if line.strip() and ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return meta, text[m.end():]


def sections(body: str) -> dict[str, str]:
    parts = re.split(r"(?m)^## ", body)
    out = {"intro": parts[0]}
    for p in parts[1:]:
        title, _, rest = p.partition("\n")
        out[title.strip()] = rest
    return out


def check(path: Path, today: str) -> list[str]:
    problems: list[str] = []
    text = path.read_text(encoding="utf-8")
    meta, body = front_matter(text)
    if not meta:
        return ["missing front matter (--- ... --- at the top)"]
    for key in REQUIRED:
        if not meta.get(key):
            problems.append(f"front matter: missing {key}")
    slug = meta.get("slug", "")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+){2,9}", slug):
        problems.append(f"slug {slug!r}: use 3-10 lowercase words joined by hyphens")
    if path.stem != slug:
        problems.append(f"file name {path.name} must be {slug}.md")
    market = None
    if meta.get("path") == f"/blog/{slug}":
        market = "global"
    elif meta.get("path") == f"/in/blog/{slug}":
        market = "in"
    else:
        problems.append(f"path {meta.get('path')!r} must be /blog/{slug} (US and UK) or /in/blog/{slug} (India)")
    if meta.get("status") != "published":
        problems.append("status must be published")
    if meta.get("topic_type") not in ("news", "guide"):
        problems.append("topic_type must be news or guide")
    if meta.get("topic_type") == "news" and not meta.get("news_url", "").startswith("http"):
        problems.append("news articles need news_url: the main source of the story")
    for key in ("date_published", "date_reviewed"):
        if meta.get(key) and meta[key] != today:
            problems.append(f"{key} {meta[key]} should be today ({today})")
    if len(meta.get("meta_title", "")) > 60:
        problems.append(f"meta_title is {len(meta['meta_title'])} chars (max 60; ' — Caegis' is appended)")
    if not 110 <= len(meta.get("meta_description", "")) <= 160:
        problems.append(f"meta_description is {len(meta.get('meta_description', ''))} chars (want 110-160)")

    secs = sections(body)
    if not secs["intro"].lstrip().startswith(">"):
        problems.append("start the body with a '> ' note (not legal advice, date the rules were checked)")
    content_secs = [k for k in secs if k not in ("intro", "FAQ", "Check posts before they go live", "Sources")]
    if not 3 <= len(content_secs) <= 9:
        problems.append(f"{len(content_secs)} content sections (## ...); want 3-9")
    for needed in ("FAQ", "Check posts before they go live", "Sources"):
        if needed not in secs:
            problems.append(f"missing section '## {needed}'")
    faqs = re.findall(r"(?m)^### ", secs.get("FAQ", ""))
    if not 3 <= len(faqs) <= 6:
        problems.append(f"FAQ has {len(faqs)} questions (### ...); want 3-6")
    main_text = body.split("## Sources")[0]
    words = len(re.findall(r"[\w₹’'-]+", re.sub(r"\]\([^)]*\)", "]", main_text)))
    if not 1000 <= words <= 2600:
        problems.append(f"{words} words before Sources; want 1,000-2,600")
    source_links = [u for u in LINK.findall(secs.get("Sources", "")) if u.startswith("http")]
    if len(source_links) < 3:
        problems.append(f"Sources lists {len(source_links)} links; want at least 3 (official pages first)")
    internal = [u for u in LINK.findall(main_text) if u.startswith("/")]
    if len(internal) < 2:
        problems.append("link at least 2 site pages in the body (e.g. the checklist, pricing, another article)")

    scan = main_text + " " + " ".join(meta.get(k, "") for k in ("meta_title", "meta_description", "h1", "lead"))
    scan = re.sub(r"(?i)\b(?:cannot|can't|can not|does not|doesn't|do not|don't|won't|will not|no|is not a) guarantee\w*", "", scan)
    scan = re.sub(r"(?i)\bnon-compliant\b", "", scan)
    for m in OVERCLAIM.finditer(scan):
        ctx = scan[max(0, m.start() - 50): m.end() + 30].replace("\n", " ")
        problems.append(f"over-claim {m.group(0)!r}: …{ctx}… (quote a source's own words only in quotation marks, or rephrase)")
    whole = text
    if market == "global":
        for m in INDIA_ONLY.finditer(whole):
            ctx = whole[max(0, m.start() - 50): m.end() + 30].replace("\n", " ")
            problems.append(f"US/UK article mentions India-only content {m.group(0)!r}: …{ctx}…")
            break
    if market == "in" and TIKTOK.search(whole):
        problems.append("India articles never mention TikTok (blocked in India since 2020)")

    # New slug and headline
    for other in CONTENT.glob("*.md"):
        if other.resolve() == path.resolve():
            continue
        o_meta, _ = front_matter(other.read_text(encoding="utf-8"))
        if not o_meta:
            continue
        if o_meta.get("slug") == slug:
            problems.append(f"slug already used by {other.name}")
        if o_meta.get("h1", "").strip().lower() == meta.get("h1", "").strip().lower():
            problems.append(f"headline already used by {other.name}")
        if meta.get("news_url") and o_meta.get("news_url") == meta.get("news_url"):
            problems.append(f"story already covered by {other.name}")
    return problems


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("article", type=Path)
    ap.add_argument("--today", default=dt.date.today().isoformat())
    args = ap.parse_args()
    problems = check(args.article, args.today)
    if problems:
        print(f"{args.article}: {len(problems)} problem(s)")
        for p in problems:
            print("  -", p)
        return 1
    print(f"ok: {args.article}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
