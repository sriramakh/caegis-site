"""Assert regional copy, pricing, hreflang and no leftover tokens."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / "public"
BANNED = re.compile(r"Hindi|Devanagari|विज्ञापन|Hinglish")
ISSUES = []

def read(rel):
    p = PUBLIC / rel
    if not p.exists():
        ISSUES.append(f"missing {rel}")
        return ""
    return p.read_text()

def must_contain(rel, *needles):
    text = read(rel)
    for n in needles:
        if n not in text:
            ISSUES.append(f"{rel} missing {n!r}")

def must_not(rel, pattern, label=None):
    text = read(rel)
    m = pattern.search(text)
    if m:
        i = m.start()
        ctx = text[max(0, i - 50): i + 50].replace("\n", " ")
        ISSUES.append(f"{rel} contains {m.group()!r} ({label or 'banned'}): …{ctx}…")

for rel in [
    "index.html", "pricing.html", "demo.html",
    "us/index.html", "us/pricing.html", "us/demo.html",
    "uk/index.html", "uk/pricing.html", "uk/demo.html",
]:
    must_not(rel, BANNED, "Hindi/Devanagari")
    must_contain(rel, 'class="region-switcher"', 'hreflang="en-IN"', 'hreflang="en-US"', 'hreflang="en-GB"', 'hreflang="x-default"')

must_contain("in/index.html", "Hindi", "ASCI")
must_contain("in/pricing.html", "₹25,000", "₹60,000", "₹1.5 lakh", "₹11,999", "₹5,999", "Individual Creator", "Up to 30 video reviews a month")
must_contain("us/pricing.html", "$450", "$1,050", "$2,700", "FTC", "$129", "$69", "Individual Creator", "Up to 30 video reviews a month")
must_contain("pricing.html", "$450", "$1,050", "$2,700", "$129", "$69", "Individual Creator")
must_contain("uk/pricing.html", "£350", "£850", "£2,200", "ASA/CAP", "£99", "£55", "Individual Creator", "Up to 30 video reviews a month")
must_contain("us/index.html", "FTC Endorsement Guides")
must_contain("uk/index.html", "ASA/CAP Code")

# Community-guidelines check, shipped in policy library 2026.11.26
for rel in ("index.html", "in/index.html", "us/index.html", "uk/index.html"):
    must_contain(
        rel,
        "Community guidelines risk flags",
        "YouTube Community Guidelines and Instagram/Meta Community Standards",
        "Do the community-guidelines flags guarantee a video is safe to post?",
        "They are risk flags, not a clearance and not legal advice",
        "It does not classify imagery yet",
        "42 rules",
    )
for rel in ("pricing.html", "in/pricing.html", "us/pricing.html", "uk/pricing.html"):
    must_contain(rel, "YouTube Community Guidelines and Instagram/Meta Community Standards risk flags")
    # creator, pilot, starter, pro, enterprise each get the bullet
    if read(rel).count("YouTube Community Guidelines and Instagram/Meta Community Standards risk flags") < 5:
        ISSUES.append(f"{rel} community-guidelines bullet is not on all five plans")
    must_not(rel, re.compile(r"manual disclosure review"), "stale manual-disclosure plan bullet")

must_contain("us/demo.html", "FTC #ad checks")
must_contain("uk/demo.html", "ASA/CAP ad labels")
must_contain("in/demo.html", "Hindi + English")
must_not("us/pricing.html", re.compile(r"₹"))
must_not("uk/pricing.html", re.compile(r"₹"))
must_not("pricing.html", re.compile(r"₹"))  # default is USD

for f in PUBLIC.rglob("*.html"):
    leftovers = re.findall(r"\{\{[a-z0-9_.]+\}\}", f.read_text())
    if leftovers:
        ISSUES.append(f"{f.relative_to(PUBLIC)} leftovers {leftovers}")

# Lead magnet: /checklist pages per region, PDFs present, US/UK editions never mention India/Hindi
for rel in ("checklist.html", "us/checklist.html", "uk/checklist.html", "us/checklist-thanks.html", "uk/checklist-thanks.html"):
    must_not(rel, BANNED, "Hindi/Devanagari")
must_contain("in/checklist.html", "ASCI", 'value="in" selected', "data-checklist-form")
must_contain("us/checklist.html", "FTC Endorsement Guides", 'value="us" selected')
must_contain("checklist.html", 'value="us" selected')
must_contain("uk/checklist.html", "CAP Code", 'value="uk" selected')
must_contain("in/checklist-thanks.html", "-india.pdf")
must_contain("us/checklist-thanks.html", "-us.pdf")
must_contain("uk/checklist-thanks.html", "-uk.pdf")
for slug in ("india", "us", "uk"):
    if not (PUBLIC / "downloads" / f"caegis-influencer-disclosure-checklist-2026-{slug}.pdf").is_file():
        ISSUES.append(f"missing downloads/{slug} PDF")
LM = ROOT / "lead-magnet"
for code in ("US", "UK"):
    md = LM / f"checklist-{code}.md"
    if md.exists():
        m = re.search(r"India|Indian|Hindi|ASCI|SEBI|₹|Devanagari", md.read_text())
        if m:
            ISSUES.append(f"{md.name} mentions {m.group()!r}")
if "Disallow: /downloads/" not in read("robots.txt"):
    ISSUES.append("robots.txt should disallow /downloads/")

sm = read("sitemap.xml")
if "xhtml:link" not in sm or 'hreflang="en-GB"' not in sm:
    ISSUES.append("sitemap.xml missing hreflang annotations")

# privacy attribution on all privacy pages
for rel in ("privacy.html", "in/privacy.html", "us/privacy.html", "uk/privacy.html"):
    must_contain(rel, "db-ip.com", "CC BY 4.0")

if ISSUES:
    print("FAIL")
    for i in ISSUES:
        print(" -", i)
    sys.exit(1)
print("ok: regional copy, pricing, hreflang, tokens, attribution")
