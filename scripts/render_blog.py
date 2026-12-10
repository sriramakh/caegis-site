#!/usr/bin/env python3
"""Render blog posts: content/blog/<slug>.md  ->  src/blog/<slug>.html (a build.py page fragment).

  .venv-lead/bin/python scripts/render_blog.py        # needs the `markdown` package (in .venv-lead)

The Markdown file is the source of truth. Front matter is simple `key: value` lines between --- markers.
`status: draft` renders the page with "draft": true, so build.py skips it unless BUILD_DRAFTS=1 (and never
adds drafts to sitemap.xml). Change it to `status: published` at publish time and re-run this script.

Special sections:  "## FAQ" (### question + answer paragraphs -> <details> + FAQPage JSON-LD),
"## Check posts before they go live" (CTA callout) and "## Sources" (small print list).
A "1. [ ] ..." list becomes the copy-paste checklist. The first blockquote becomes the not-legal-advice note.

The `path` decides the market: /in/blog/<slug> is an India article, /blog/<slug> a US and UK article (see
MARKETS). Optional front matter: `kicker` (the line above the title), `breadcrumb` (short name in the
breadcrumb, default: the slug in words), `about` (schema.org topics, separated by `;`).
"""
import datetime as dt
import html
import json
import re
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content" / "blog"
OUT = ROOT / "src" / "blog"
CTA_HEADING = "Check posts before they go live"

# Per-market defaults. The CTA buttons keep the data-track names analytics already uses.
MARKETS = {
    "in": {
        "lang": "en-IN", "home": "/in/", "blog": "/in/blog", "kicker": "India · ASCI &amp; CCPA",
        "about": ["ASCI Guidelines for Influencer Advertising in Digital Media", "Influencer marketing disclosure in India"],
        "checklist": ("/in/checklist", "Get the free India checklist"), "demo": "/in/demo",
    },
    "global": {
        "lang": "en", "home": "/", "blog": "/blog", "kicker": "US &amp; UK · FTC, ASA &amp; CMA",
        "about": ["Influencer marketing disclosure in the United States and the United Kingdom"],
        "checklist": ("/checklist", "Get the free disclosure checklist"), "demo": "/demo",
    },
}


def market_of(path: str) -> str:
    if path.startswith("/in/blog/"):
        return "in"
    if path.startswith("/blog/"):
        return "global"
    raise SystemExit(f"path {path!r} must start with /in/blog/ (India) or /blog/ (US and UK)")


def front_matter(text: str) -> tuple[dict, str]:
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        raise SystemExit("missing front matter")
    meta = {}
    for line in m.group(1).splitlines():
        if line.strip():
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return meta, text[m.end():]


def md(text: str) -> str:
    return markdown.markdown(text, extensions=["tables", "sane_lists"], output_format="html")


def plain(text: str) -> str:
    """Markdown answer -> plain text for JSON-LD."""
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"[*_`]", "", text)
    return re.sub(r"\s+", " ", text).strip()


def slugify(s: str) -> str:
    s = re.sub(r"^\d+\.\s*", "", s.lower())
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def polish(h: str) -> str:
    # external links open in a new tab, like the rest of the site
    h = re.sub(r'<a href="(https?://[^"]+)">', r'<a href="\1" rel="noopener" target="_blank">', h)
    # tables
    h = h.replace("<table>", '<div class="table-wrap"><table class="post-table">').replace("</table>", "</table></div>")
    # h2 anchors
    h = re.sub(r"<h2>(.*?)</h2>", lambda m: f'<h2 id="{slugify(re.sub("<[^>]+>", "", m.group(1)))}">{m.group(1)}</h2>', h)
    # copy-paste checklist
    if "[ ]" in h:
        h = re.sub(r"<ol>(\s*<li>\[ \])", r'<ol class="post-checklist">\1', h)
        h = h.replace("<li>[ ] ", "<li>☐ ")
    return h


def split_sections(body: str) -> dict[str, str]:
    parts = re.split(r"(?m)^## ", body)
    out = {"intro": parts[0]}
    for p in parts[1:]:
        title, _, rest = p.partition("\n")
        out[title.strip()] = rest
    return out


def author_ld(byline: str, site: str) -> dict:
    """Article author for JSON-LD, always the visible byline: "Name (Caegis)" is a person, anything else the team."""
    org = {"@type": "Organization", "name": "Caegis", "url": site + "/"}
    person = re.fullmatch(r"(.+?) \(Caegis\)", byline)
    if person:
        return {"@type": "Person", "name": person.group(1), "worksFor": org}
    return {**org, "name": byline}


def render(path: Path) -> Path:
    meta, body = front_matter(path.read_text(encoding="utf-8"))
    sections = split_sections(body)
    order = [k for k in sections if k != "intro"]
    article_keys = [k for k in order if k not in ("FAQ", CTA_HEADING, "Sources")]

    # intro: first blockquote = note
    intro = sections["intro"].strip()
    note_md = ""
    m = re.match(r"((?:^>.*\n?)+)", intro, re.M)
    if m:
        note_md = re.sub(r"(?m)^>\s?", "", m.group(1))
        intro = intro[m.end():].strip()
    toc = "\n".join(f'            <li><a href="#{slugify(k)}">{html.escape(re.sub(r"^\d+\.\s*", "", k))}</a></li>' for k in article_keys + ["FAQ"])
    article_html = polish(md(intro + "\n\n" + "\n\n".join(f"## {k}\n{sections[k]}" for k in article_keys)))

    # FAQ
    faq_items = []
    for qblock in re.split(r"(?m)^### ", sections.get("FAQ", ""))[1:]:
        q, _, a = qblock.partition("\n")
        faq_items.append((q.strip(), a.strip()))
    faq_html = "\n".join(
        f"          <details>\n            <summary>{html.escape(q)}</summary>\n            {polish(md(a))}\n          </details>"
        for q, a in faq_items
    )
    cta_html = polish(md(sections.get(CTA_HEADING, "").strip()))
    sources_html = polish(md(sections.get("Sources", "").strip()))

    site = "{{site_url}}"
    url = site + meta["path"]
    mk = MARKETS[market_of(meta["path"])]
    about = [a.strip() for a in meta["about"].split(";")] if meta.get("about") else mk["about"]
    kicker = html.escape(meta["kicker"]) if meta.get("kicker") else mk["kicker"]
    crumb = html.escape(meta.get("breadcrumb") or meta["slug"].replace("-", " ").capitalize())
    article_ld = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": meta["h1"],
        "description": meta["meta_description"],
        "inLanguage": mk["lang"],
        "datePublished": meta["date_published"],
        "dateModified": meta.get("date_reviewed", meta["date_published"]),
        "author": author_ld(meta["author"], site),
        "publisher": {"@type": "Organization", "name": "Caegis", "url": site + "/", "logo": {"@type": "ImageObject", "url": site + "/assets/img/logo-mark.png"}},
        "image": site + ("/assets/img/og-image-in.png" if market_of(meta["path"]) == "in" else "/assets/img/og-image.png"),
        "mainEntityOfPage": {"@type": "WebPage", "@id": url},
        "about": about,
    }
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": plain(a)}} for q, a in faq_items
        ],
    }
    crumbs_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Caegis", "item": site + mk["home"]},
            {"@type": "ListItem", "position": 2, "name": "Blog", "item": site + mk["blog"]},
            {"@type": "ListItem", "position": 3, "name": meta["h1"], "item": url},
        ],
    }
    ld = "\n".join(
        f'  <script type="application/ld+json">{json.dumps(o, ensure_ascii=False, separators=(",", ":"))}</script>'
        for o in (article_ld, faq_ld, crumbs_ld)
    )

    words = len(re.findall(r"[\w₹’'-]+", re.sub(r"\]\([^)]*\)", "]", body.split("## Sources")[0])))
    minutes = max(1, round(words / 230))
    reviewed = dt.date.fromisoformat(meta.get("date_reviewed", meta["date_published"]))
    reviewed_h = f"{reviewed.day} {reviewed:%B %Y}"

    page_meta = {
        "title": meta["meta_title"] + " — Caegis",
        "description": meta["meta_description"],
        "path": meta["path"],
        "og_type": "article",
        "priority": "0.7",
        "body_class": "page-blog page-post",
        "draft": meta.get("status", "draft") != "published",
        "h1": meta["h1"],
        "lead": meta["lead"],
        "author": meta["author"],
        "date_published": meta["date_published"],
        "date_modified": meta.get("date_reviewed", meta["date_published"]),
    }
    if meta.get("kicker"):
        page_meta["kicker"] = kicker
    out = f"""<!--meta {json.dumps(page_meta, ensure_ascii=False)} -->
<!--head
{ld}
-->
    <article class="section post" aria-labelledby="post-title">
      <div class="container prose">
        <nav class="breadcrumb" aria-label="Breadcrumb"><a href="{mk["blog"]}">Blog</a> <span aria-hidden="true">›</span> <span>{crumb}</span></nav>
        <p class="kicker">{kicker}</p>
        <h1 id="post-title">{html.escape(meta["h1"])}</h1>
        <p class="lead post-lead">{html.escape(meta["lead"])}</p>
        <p class="post-meta">By <strong>{html.escape(meta["author"])}</strong> · Last reviewed <time datetime="{reviewed.isoformat()}">{reviewed_h}</time> · {minutes} min read</p>
        <div class="draft-banner post-note" role="note">
          {md(note_md).strip()}
        </div>
        <nav class="post-toc" aria-label="On this page">
          <p class="post-toc-title">On this page</p>
          <ol>
{toc}
          </ol>
        </nav>
{article_html}
        <div class="callout post-cta">
          <h2 id="cta">{CTA_HEADING}</h2>
          {cta_html}
          <p class="post-cta-actions"><a class="btn btn-primary" href="{mk["checklist"][0]}" data-track="cta_blog_checklist">{mk["checklist"][1]}</a> <a class="btn btn-outline" href="{mk["demo"]}" data-track="cta_blog_demo">Book a demo or pilot</a></p>
        </div>
        <h2 id="faq">FAQ</h2>
        <div class="faq post-faq">
{faq_html}
        </div>
        <h2 id="sources">Sources</h2>
        <div class="post-sources">
          {sources_html}
        </div>
        <p class="muted small post-disclaimer">Not legal advice. Caegis gives automated, heuristic guidance; rules summarised here as published on {reviewed_h}. Check the sources for updates before relying on them.</p>
      </div>
    </article>
"""
    OUT.mkdir(parents=True, exist_ok=True)
    dest = OUT / f"{meta['slug']}.html"
    dest.write_text(out, encoding="utf-8")
    print(f"{path.name} -> {dest.relative_to(ROOT)} ({words} words excl. sources, draft={page_meta['draft']})")
    return dest


if __name__ == "__main__":
    for p in sorted(CONTENT.glob("*.md")):
        if p.read_text(encoding="utf-8").startswith("---\n"):  # skip notes such as PUBLISH.md
            render(p)
