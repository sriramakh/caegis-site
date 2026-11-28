#!/usr/bin/env python3
"""Render the lead-magnet checklists (checklist-XX.md) to print-ready PDFs styled like caegis.club.

  .venv-lead/bin/python lead-magnet/build_pdfs.py

Needs: python-markdown and Playwright with Chrome (both in .venv-lead). Writes:
  lead-magnet/checklist-XX.pdf             print-ready PDF
  lead-magnet/build/checklist-XX.html      the intermediate HTML (for review)
  lead-magnet/build/checklist-XX-p1.png    page-1 preview (needs pdftoppm)
  src/static/downloads/caegis-...-XX.pdf   copy served by the site build
"""
from __future__ import annotations

import html
import re
import shutil
import subprocess
from pathlib import Path

import markdown
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BUILD = HERE / "build"
DOWNLOADS = ROOT / "src" / "static" / "downloads"
EDITIONS = {"IN": "india", "US": "us", "UK": "uk"}
PUBLIC_NAME = "caegis-influencer-disclosure-checklist-2026-{slug}.pdf"

LOGO = ('<svg class="mark" viewBox="0 0 32 32" aria-hidden="true"><defs><linearGradient id="bm" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="#7aa2ff"/><stop offset="1" stop-color="#2fd4b5"/></linearGradient></defs>'
        '<path d="M16 2.5 4.5 6.8v8.4c0 7.2 4.9 12.6 11.5 14.3 6.6-1.7 11.5-7.1 11.5-14.3V6.8L16 2.5Z" fill="url(#bm)"/>'
        '<path d="M20.6 11.6a6 6 0 1 0 0 8.8" fill="none" stroke="#0a0f1f" stroke-width="2.6" stroke-linecap="round"/>'
        '<path d="m14.2 16.1 1.9 1.9 3.4-3.6" fill="none" stroke="#0a0f1f" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>')

FONTS = HERE / "fonts"
FONT_FACES = "".join(
    f'@font-face {{ font-family: "InterPDF"; src: url("{(FONTS / f).as_uri()}") format("truetype"); font-weight: {w}; font-style: {s}; }}\n'
    for f, w, s in [("Inter-Regular.ttf", 400, "normal"), ("Inter-Medium.ttf", 500, "normal"), ("Inter-SemiBold.ttf", 600, "normal"),
                    ("Inter-Bold.ttf", 700, "normal"), ("Inter-ExtraBold.ttf", 800, "normal"), ("Inter-Italic.ttf", 400, "italic")])

CSS = FONT_FACES + """
@page { size: A4; margin: 12mm 0 14mm 0; }
@page :first { margin-top: 0; }
:root { --ink:#0a0f1f; --ink2:#111833; --text:#0f172a; --text2:#475569; --muted:#64748b; --line:#e2e8f0;
        --alt:#f6f8fc; --brand:#4f7cff; --brand2:#2fd4b5; --brandink:#2a55e0; }
* { box-sizing: border-box; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { margin: 0; font-family: InterPDF, "Noto Sans", system-ui, -apple-system, "Segoe UI", Roboto, Arial, sans-serif;
       color: var(--text); font-size: 8.3pt; line-height: 1.36; padding: 0 13mm; }
a { color: var(--brandink); text-decoration: none; }
strong { font-weight: 700; }
.cover { margin: 0 -13mm 4mm; padding: 9mm 13mm 6.5mm; color: #fff;
         background: radial-gradient(120% 140% at 100% 0%, #1d2a63 0%, var(--ink2) 45%, var(--ink) 100%); position: relative; }
.cover::after { content: ""; position: absolute; left: 0; right: 0; bottom: 0; height: 3px;
                background: linear-gradient(90deg, var(--brand), var(--brand2)); }
.brand { display: flex; align-items: center; gap: 8px; font-weight: 800; font-size: 13pt; letter-spacing: -.01em; }
.brand .mark { width: 24px; height: 24px; }
.brand .url { margin-left: auto; font-weight: 600; font-size: 8.5pt; color: #b9c6ee; }
.kicker { margin: 5.5mm 0 1.2mm; text-transform: uppercase; letter-spacing: .16em; font-size: 7.6pt; font-weight: 750; color: var(--brand2); }
h1 { font-size: 22pt; line-height: 1.08; letter-spacing: -.025em; margin: 0 0 2.5mm; font-weight: 800; }
h1 .ed { background: linear-gradient(90deg, #8fb0ff, #2fd4b5); -webkit-background-clip: text; background-clip: text; color: transparent; }
.subtitle { color: #c3cdeb; font-size: 9.6pt; max-width: 165mm; margin: 0 0 4mm; }
.pills { display: flex; gap: 6px; flex-wrap: wrap; }
.pill { font-size: 7.4pt; font-weight: 650; border: 1px solid rgba(255,255,255,.22); background: rgba(255,255,255,.06);
        color: #e6ecff; padding: 1.2mm 2.6mm; border-radius: 999px; }
blockquote { margin: 0 0 4mm; padding: 2.6mm 3.6mm; background: var(--alt); border-left: 3px solid var(--brand);
             border-radius: 0 8px 8px 0; color: var(--text2); }
blockquote p { margin: 0; }
.cols { column-count: 2; column-gap: 7mm; column-fill: balance; }
section { break-inside: auto; margin: 0 0 3mm; }
section h2 { break-after: avoid; font-size: 11pt; letter-spacing: -.01em; margin: 0 0 1.6mm; padding-bottom: 1.2mm;
             border-bottom: 1.5px solid var(--line); color: var(--ink); font-weight: 780; }
section h2 .n { color: var(--brand); margin-right: 1.5mm; }
p { margin: 0 0 1.8mm; }
ul, ol { margin: 0 0 1.8mm; padding-left: 0; list-style: none; }
li { position: relative; padding-left: 5mm; margin: 0 0 .9mm; }
li.task::before { content: ""; position: absolute; left: 0; top: .5mm; width: 2.9mm; height: 2.9mm;
                  border: 1.3px solid #7d93c9; border-radius: 2px; background: #fff; }
ul:not(.tasks) > li::before { content: ""; position: absolute; left: 1.2mm; top: 1.55mm; width: 1.3mm; height: 1.3mm;
                  border-radius: 50%; background: var(--brand); }
section.quick { break-inside: avoid; background: linear-gradient(180deg, #f1f5ff, #f6fbff); border: 1.5px solid #c9d6ff;
                border-radius: 10px; padding: 3mm 3.6mm 2mm; column-span: all; }
section.quick h2 { border-bottom-color: #c9d6ff; }
section.quick ol { columns: 2; column-gap: 6mm; counter-reset: q; }
section.quick li { padding-left: 10.5mm; counter-increment: q; font-size: 8pt; margin-bottom: .7mm; }
section.quick li.task::before { left: 5mm; }
section.quick li::after { content: counter(q); position: absolute; left: 0; top: 0; width: 4mm; text-align: right;
                          font-weight: 800; color: var(--brandink); }
section.helps { break-inside: avoid; column-span: all; background: var(--ink); color: #dfe6fb; border-radius: 10px;
                padding: 3.2mm 4mm 1.6mm; position: relative; overflow: hidden; }
section.helps::before { content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 3px;
                        background: linear-gradient(180deg, var(--brand), var(--brand2)); }
section.helps h2 { color: #fff; border-bottom-color: rgba(255,255,255,.14); }
section.helps a { color: #8fb0ff; font-weight: 700; }
section.sources { font-size: 7pt; color: var(--text2); margin-bottom: 0; }
section.sources ul { columns: 2; column-gap: 6mm; }
section.sources h2 { font-size: 8.6pt; margin-bottom: 1.2mm; }
section.sources li { margin-bottom: .6mm; }
section.sources em, section.sources p em { color: var(--muted); }
.legal { font-size: 7.2pt; color: var(--muted); margin-top: 2mm; }
#c2 { break-before: page; }
.sheet { margin-top: 0; }
#c2 section:last-child, #c1 section:last-child { margin-bottom: 0; }
.sheet section.quick { padding: 3mm 4mm 2mm; }
.signoff { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1mm 6mm; margin: 1mm 0 1mm; font-size: 7.4pt; color: var(--text2); }
.signoff div { border-bottom: 1px solid #b8c6e6; padding: 3.2mm 0 .6mm; }
section.helps { margin-top: 3mm; }
"""


MM = 96 / 25.4
# Move flow sections into #c1 (page 1, under the cover) until the 2-column box would overflow, rest into #c2 (page 2).
SPLIT_JS = """() => {
  const MM = %f, c1 = document.getElementById('c1'), c2 = document.getElementById('c2');
  document.body.style.width = (210 * MM) + 'px';
  const cover = document.querySelector('.cover'), intro = document.querySelector('blockquote');
  const used = cover.getBoundingClientRect().height + 4 * MM + intro.getBoundingClientRect().height + 4 * MM;
  const a1 = (297 - 14) * MM - used - 2 * MM, a2 = (297 - 12 - 14) * MM - 2 * MM;
  const secs = Array.from(c1.children);
  secs.forEach(s => s.remove());
  let n1 = 0;
  for (const s of secs) {
    c1.appendChild(s);
    if (c1.getBoundingClientRect().height > a1) { c1.removeChild(s); break; }
    n1++;
  }
  secs.slice(n1).forEach(s => c2.appendChild(s));
  document.body.style.width = '';
  return {n1, h1: c1.getBoundingClientRect().height, a1, h2: c2.getBoundingClientRect().height, a2};
}""" % MM


def parse(md_path: Path) -> tuple[dict[str, str], str]:
    text = md_path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    meta = {}
    if m:
        for line in m.group(1).splitlines():
            k, _, v = line.partition(":")
            meta[k.strip()] = v.strip()
        text = text[m.end():]
    return meta, text


def to_html(body_md: str) -> str:
    body = markdown.markdown(body_md, extensions=["sane_lists"])
    # task-list items: "<li>[ ] ..." -> class="task"
    body = re.sub(r"<li>\s*(?:<p>)?\[ \]\s*", '<li class="task">', body)
    body = re.sub(r"<ul>(\s*<li class=\"task\">)", r'<ul class="tasks">\1', body)
    body = re.sub(r"<ol>(\s*<li class=\"task\">)", r'<ol class="tasks">\1', body)
    # wrap each <h2> section; number the numbered ones in the brand colour
    parts = re.split(r"(?=<h2>)", body)
    intro, sections = parts[0], parts[1:]
    flow, full = [], []
    for s in sections:
        title = re.match(r"<h2>(.*?)</h2>", s).group(1)
        low = title.lower()
        cls = ("quick" if low.startswith("pre-publish quick check") else
               "helps" if low.startswith("how caegis helps") else
               "sources" if low.startswith("sources") else "")
        m = re.match(r"(\d+)\.\s+(.*)", title)
        if m:
            s = s.replace(f"<h2>{title}</h2>", f'<h2><span class="n">{m.group(1)}</span>{m.group(2)}</h2>', 1)
        (full if cls else flow).append(f'<section class="{cls}">{s}</section>')
    out = [intro, '<div class="cols" id="c1">', *flow, "</div>", '<div class="cols" id="c2"></div>',
           '<div class="sheet">', *full, "</div>"]
    html_body = "\n".join(out)
    html_body = re.sub(r'(<section class="quick">.*?</ol>)', r'\1<div class="signoff"><div>Post / creator</div><div>Checked by</div><div>Date approved</div></div>',
                       html_body, count=1, flags=re.S)
    # legal line at the very end: last <p><em>..</em></p>
    html_body = re.sub(r"<p><em>(Not legal advice\..*?)</em></p>", r'<p class="legal">\1</p>', html_body)
    return html_body


def page(meta: dict[str, str], body_html: str) -> str:
    title = html.escape(meta.get("title", "Checklist"))
    edition = html.escape(meta.get("edition", ""))
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>{title} — {edition} edition | Caegis</title><style>{CSS}</style></head><body>
<header class="cover">
  <div class="brand">{LOGO}<span>Caegis</span><span class="url">caegis.club</span></div>
  <p class="kicker">Free checklist · {edition} edition</p>
  <h1>{title}<br><span class="ed">{edition}</span></h1>
  <p class="subtitle">{html.escape(meta.get('subtitle', ''))}</p>
  <div class="pills"><span class="pill">Updated {html.escape(meta.get('updated', ''))}</span>
    <span class="pill">For agencies &amp; brand teams</span><span class="pill">Not legal advice</span></div>
</header>
{body_html}
</body></html>"""


def main() -> None:
    BUILD.mkdir(exist_ok=True)
    DOWNLOADS.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        ctx = browser.new_context()
        for code, slug in EDITIONS.items():
            meta, md = parse(HERE / f"checklist-{code}.md")
            doc = page(meta, to_html(md))
            html_path = BUILD / f"checklist-{code}.html"
            html_path.write_text(doc, encoding="utf-8")
            pg = ctx.new_page()
            pg.goto(html_path.as_uri(), wait_until="load")
            pg.emulate_media(media="print")
            fit = pg.evaluate(SPLIT_JS)
            print(f"{code}: page-1 sections={fit['n1']} ({fit['h1']:.0f}/{fit['a1']:.0f}px), page-2 ({fit['h2']:.0f}/{fit['a2']:.0f}px)")
            if fit["h2"] > fit["a2"]:
                print(f"  WARNING {code}: page-2 content overflows; shorten the copy")
            footer = (
                '<div style="width:100%;font-family:DejaVu Sans,sans-serif;font-size:6.5px;color:#64748b;'
                'padding:0 13mm;display:flex;justify-content:space-between;">'
                f'<span>Caegis · 2026 Influencer Disclosure Checklist — {html.escape(meta.get("edition", ""))} · caegis.club</span>'
                '<span>Not legal advice · <span class="pageNumber"></span>/<span class="totalPages"></span></span></div>'
            )
            pdf_path = HERE / f"checklist-{code}.pdf"
            pg.pdf(path=str(pdf_path), format="A4", print_background=True, prefer_css_page_size=True,
                   display_header_footer=True, header_template="<span></span>", footer_template=footer)
            pg.close()
            shutil.copyfile(pdf_path, DOWNLOADS / PUBLIC_NAME.format(slug=slug))
            if shutil.which("pdftoppm"):
                subprocess.run(["pdftoppm", "-png", "-r", "110", "-f", "1", "-l", "1", "-singlefile",
                                str(pdf_path), str(BUILD / f"checklist-{code}-p1")], check=True)
            pages = subprocess.run(["pdfinfo", str(pdf_path)], capture_output=True, text=True).stdout if shutil.which("pdfinfo") else ""
            n = re.search(r"Pages:\s+(\d+)", pages)
            print(f"{code}: {pdf_path.name} ({n.group(1) if n else '?'} pages) -> {PUBLIC_NAME.format(slug=slug)}")
        browser.close()


if __name__ == "__main__":
    main()
