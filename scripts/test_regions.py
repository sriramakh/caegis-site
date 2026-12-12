"""Assert regional copy, pricing, hreflang, OG images and no leftover tokens.

Content rule (README): Hindi, ASCI, CCPA, SEBI, INR prices and India-only stories appear only on /in/. Every built HTML page outside
public/in/ is scanned for INDIA_ONLY terms; the neutral word "India" and the IN region-switcher label are allowed.
"""
import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / "public"
sys.path.insert(0, str(ROOT / "scripts"))
from render_og import VARIANTS as OG_VARIANTS  # noqa: E402

BANNED = re.compile(r"Hindi|Devanagari|विज्ञापन|Hinglish")
INDIA_ONLY = re.compile(r"Hindi|Hinglish|Devanagari|Tamil|Telugu|Malayalam|Kannada|[\u0900-\u0DFF]|\bASCI\b|\bCCPA\b|\bSEBI\b|₹|\bINR\b|\blakh\b|\bcrore\b|\bGST\b|/in/blog|CarryMinati|Baap of Chart")
# Coverage wording retired when the FTC / ASA-CAP-CMA / India market packs shipped (rule library 2026.11.28), and
# over-claims we never make. Banned on every built page.
RETIRED = re.compile(r"rolling out|being aligned|being extended|not in the rule library yet|coming soon|\b42 rules\b"
                     r"|FTC[- ]compliant|ASA[- ]approved|CAP[- ]approved|covers all (?:the )?rules"
                     r"|complete (?:FTC|CAP|ASA|rule) (?:rule )?library|full (?:FTC|CAP) rule library"
                     r"|\b63 rules\b|Not yet\. Caegis checks YouTube Shorts", re.I)
OG_IN = "/assets/img/og-image-in.png"
OG_DEFAULT = "/assets/img/og-image.png"
ISSUES = []

def read(rel):
    p = PUBLIC / rel
    if not p.exists():
        ISSUES.append(f"missing {rel}")
        return ""
    return p.read_text(encoding="utf-8")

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
# Market-aware pages (2026-12-01): the IN region link and the India market card are /in/ only; legal pages are listed.
for rel in ("index.html", "us/index.html", "uk/index.html", "pricing.html", "us/demo.html", "uk/terms.html"):
    must_not(rel, re.compile(r'data-set-region="in"|<h3>India</h3>|value="IN"'), "India link, card or option")
must_contain("in/index.html", 'data-set-region="in"', "<h3>India</h3>")
must_contain("index.html", "<h3>Everywhere else</h3>")
must_contain("sitemap.xml", "https://caegis.club/terms</loc>", "https://caegis.club/uk/terms</loc>")
for rel in ("terms.html", "privacy.html", "us/terms.html", "us/privacy.html"):
    must_not(rel, re.compile(r"<mark>|\[(?:legal entity|registered address|date|Chennai|confirm)"), "legal placeholder")
    must_contain(rel, "Draft, pending legal review.")
must_contain("privacy.html", "Umami")
if (PUBLIC / "blog" / "index.html").exists() and "<h1 id=\"blog-title\">Blog</h1>" not in read("blog/index.html"):
    ISSUES.append("blog/index.html is not the US/UK blog index")
# TikTok (rule library 2026.12.01): offered on /, /us/ and /uk/; on /in/ only in the FAQ, because TikTok is blocked in India.
for rel in ("index.html", "us/index.html", "uk/index.html"):
    must_contain(rel, "YouTube, Instagram and TikTok rules", "TikTok Community Guidelines", "90 rules", "Do you support TikTok?")
must_contain("in/index.html", "blocked in India since June 2020", "90 rules", "official YouTube and Instagram rules")
must_contain("in/pricing.html", "₹25,000", "₹60,000", "₹1.5 lakh", "₹11,999", "₹5,999", "Individual Creator", "Up to 100 video reviews a month")
must_contain("us/pricing.html", "$450", "$1,050", "$2,700", "FTC", "$129", "$69", "Individual Creator", "Up to 100 video reviews a month")
must_contain("pricing.html", "$450", "$1,050", "$2,700", "$129", "$69", "Individual Creator")
must_contain("uk/pricing.html", "£350", "£850", "£2,200", "ASA/CAP", "£99", "£55", "Individual Creator", "Up to 100 video reviews a month")
must_contain("us/index.html", "FTC Endorsement Guides",
             "Disclosure wording checked against FTC guidance, cited to the FTC’s own pages",
             "a US pack of FTC guidance", "Checked against FTC guidance and platform rules for the audience markets you choose, cited")
must_contain("index.html", "Disclosure wording checked against FTC guidance, cited to the FTC’s own pages")  # default = US
must_contain("uk/index.html", "ASA/CAP Code",
             "Ad-label wording checked against ASA, CAP and CMA guidance, cited to their own pages",
             "plus a UK pack (", "Checked against ASA, CAP and CMA guidance and platform rules for the audience markets you choose, cited")
must_contain("in/index.html", "Department of Consumer Affairs", "An India pack of 5 rules",
             "We also post for US or UK audiences. Does it check their rules?")
must_contain("us/pricing.html", "Ad-disclosure checks against platform rules and FTC guidance", "Yes, as a US market pack")
must_contain("uk/pricing.html", "Ad-disclosure checks against platform rules and ASA, CAP and CMA guidance", "Yes, as a UK market pack")
must_contain("in/pricing.html", "Yes, as market packs")

must_contain(
    "in/pricing.html",
    "https://cdn.razorpay.com/static/widget/subscription-button.js",
    'data-subscription_button_id="pl_U7I2GvjPhNKID1"',
    'data-subscription_button_id="pl_U7I4BpRcf8X1r0"',
    'id="billing-monthly" value="monthly" checked',
    'id="billing-yearly" value="yearly"',
    "₹59,999",
    "2 months free",
    "Pay for one month",
    "activated automatically",
    'class="rzp-sub-form" data-plan="monthly"',
    'class="rzp-sub-form" data-plan="yearly"',
    "https://rzp.io/rzp/caegis-creator-monthly",
)
for rel in ("pricing.html", "us/pricing.html", "uk/pricing.html"):
    must_not(rel, re.compile(r"rzp\.io"), "Razorpay payment link must not appear outside India")
    must_not(rel, re.compile(r"pl_U7I2GvjPhNKID1|pl_U7I4BpRcf8X1r0"), "subscription button ids must not appear outside India")
    must_not(rel, re.compile(r"subscription-button\.js"), "Razorpay widget must not appear outside India")

must_contain(
    "us/pricing.html",
    "https://cdn.paddle.com/paddle/v2/paddle.js",
    "pri_01m94qhw5960tsjgt7g5f84scw",
    "Subscribe: $69/month",
    "https://caegis.club/us/payment-thanks",
)
must_contain(
    "pricing.html",
    "https://cdn.paddle.com/paddle/v2/paddle.js",
    "pri_01m94qhw5960tsjgt7g5f84scw",
    "Subscribe: $69/month",
)
must_contain(
    "uk/pricing.html",
    "https://cdn.paddle.com/paddle/v2/paddle.js",
    "pri_01m94qjd3qx6h3prajmarmc0ns",
    "Subscribe: £55/month",
    "https://caegis.club/uk/payment-thanks",
)
must_contain("index.html", "https://cdn.paddle.com/paddle/v2/paddle.js", 'id="paddle-boot"')
must_not("in/pricing.html", re.compile(r"cdn\.paddle\.com|pri_01m94"), "Paddle must not appear on India pricing")
must_not("in/index.html", re.compile(r"cdn\.paddle\.com"), "Paddle.js must not load on the India home page")
must_contain("us/payment-thanks.html", "Payment received.", "https://app.caegis.club/login")
# Prices are shown in the page's own currency only: no "≈ US$..." conversions, no empty price notes.
for f in sorted(PUBLIC.rglob("*.html")):
    rel = f.relative_to(PUBLIC).as_posix()
    must_not(rel, re.compile(r"≈\s*(?:from\s+)?US\$|\(approx\.\)|approximate conversion"), "currency conversion")
    must_not(rel, re.compile(r'<p class="(?:usd|price-note)">\s*</p>'), "empty price note")

# Features shipped with the creator release: on every home page, and true for every card under "in the product today"
for rel in ("index.html", "in/index.html", "us/index.html", "uk/index.html"):
    must_contain(rel, "Everything below is in the product today", "Market-aware disclosure", "Brand-brief checks",
                 "Instant caption check", "One readiness verdict", "No issues found by these checks", "Insights",
                 "For individual creators", "Which country’s rules does Caegis apply?", "Do you support TikTok?")

# Landing structure shared with the app's landing page (creatorshield frontend LandingPage.tsx), on every home page
for rel in ("index.html", "in/index.html", "us/index.html", "uk/index.html"):
    must_contain(rel, "Years to build.", "One upload to <span class=\"h1-hot\">lose.</span>", "Example report", 'id="why"', "After you post, the clock",
                 'id="stories"', "30 million followers deleted overnight", "Not every ban is your fault",
                 "What it cannot do:", "The ten-second fix", "Illustrative scenarios · not real accounts",
                 'id="how"', 'id="features"', "Cross-client repost catalogue", ">Agencies<", ">New<",
                 'id="use-cases"', "Your next upload is the one that counts.", 'id="sources"',
                 # site-only sections kept on the home page
                 'id="pricing"', "Design-partner pilot", "Agency Starter", "Agency Pro", "Enterprise &amp; brands",
                 "What Caegis won’t promise", "Caegis vs. manual review", 'id="built-for"', '/checklist"',
                 'href="https://app.caegis.club/"')
    text = read(rel)
    # Public CTAs go to the demo form or pricing. The app is login-only apart from its landing page, the sign-in
    # page and the partner portal's sign-in and sign-up, so those are the only app links allowed here.
    deep = r'href="https://app\.caegis\.club/(?!login"|partner/login"|partner/join")[^"]'
    if '/demo"' not in text or re.search(deep, text):
        ISSUES.append(f"{rel}: CTAs must point at /demo; link the app only at /, /login or /partner/(login|join)")
    # Every [n] source marker has a matching entry in the numbered Sources list
    refs = {int(n) for n in re.findall(r'aria-label="Source (\d+):', text)}
    listed = {int(n) for n in re.findall(r'<span class="src-n">(\d+)\.</span>', text)}
    if not refs or not refs <= listed:
        ISSUES.append(f"{rel}: source markers {sorted(refs - listed)} missing from the Sources list")
must_contain("in/index.html", "CarryMinati", "Baap of Chart", "₹50 lakh", "98%", "India (ASCI)", "हिन्दी, தமிழ், తెలుగు, മലയാളം, ಕನ್ನಡ", "Which Indian languages do you support?")
must_contain("in/index.html", "₹5,999", "₹0–15,000", "₹25,000", "₹60,000", "from ₹1.5 lakh / month")
for rel in ("index.html", "us/index.html"):
    must_contain(rel, "$69", "$0–250", "$450", "$1,050", "from $2,700 / month", "US (FTC)", "$50,120", "FTC Warns Two Trade Associations")
must_contain("uk/index.html", "£55", "£0–200", "£350", "£850", "from £2,200 / month", "34%", "57%",
             "Influencer Ad Disclosure on Social Media")

# Community-guidelines check, shipped in policy library 2026.11.26
CG_PLATFORMS = {
    "in/index.html": "YouTube Community Guidelines and Instagram/Meta Community Standards",
    **{rel: "YouTube Community Guidelines, Instagram/Meta Community Standards and TikTok Community Guidelines"
       for rel in ("index.html", "us/index.html", "uk/index.html")},
}
for rel, platforms in CG_PLATFORMS.items():
    must_contain(
        rel,
        "Community guidelines risk flags",
        platforms,
        "Do the community-guidelines flags guarantee a video is safe to post?",
        "They are risk flags, not a clearance and not legal advice",
        "It does not classify imagery yet",
        "90 rules",
    )
PRICE_CG = {
    "in/pricing.html": "YouTube Community Guidelines and Instagram/Meta Community Standards risk flags",
    **{rel: "YouTube, Instagram/Meta and TikTok community-guideline risk flags"
       for rel in ("pricing.html", "us/pricing.html", "uk/pricing.html")},
}
for rel, bullet in PRICE_CG.items():
    must_contain(rel, bullet)
    # creator, pilot, starter, pro, enterprise each get the bullet
    if read(rel).count(bullet) < 5:
        ISSUES.append(f"{rel} community-guidelines bullet is not on all five plans")
    must_not(rel, re.compile(r"manual disclosure review"), "stale manual-disclosure plan bullet")

must_contain("us/demo.html", "FTC #ad checks")
must_contain("uk/demo.html", "ASA/CAP ad labels")
must_contain("in/demo.html", "Hindi + English")
# Caegis Club partner programme: same tiers everywhere, local currency, tax and disclosure rules.
for rel in ("partners.html", "us/partners.html", "uk/partners.html", "in/partners.html"):
    must_contain(rel, "Club Member", "Club Gold", "Club Elite", "<strong>20%</strong>", "<strong>25%</strong>",
                 "<strong>30%</strong>", "1–99", "100–499", "500 and up", "first 12 months", "10% for as long as",
                 "15% of each paid invoice", 'href="https://app.caegis.club/partner/join"', "45 days after the month ends")
must_contain("in/partners.html", "after GST and payment fees", "₹49,000", "TDS", "ASCI", "Indian rupees", "₹2,000")
must_contain("us/partners.html", "after sales tax and payment fees", "$650", "FTC Endorsement Guides", "$25")
must_contain("partners.html", "$650", "US dollars")
must_contain("uk/partners.html", "after VAT and payment fees", "£520", "CAP Code", "pounds sterling", "£20")
for rel in ("index.html", "in/index.html", "uk/pricing.html"):
    must_contain(rel, "/partners\">Caegis Club partner programme</a>")
must_contain("in/pricing.html", 'href="/in/partners">See the rates and join</a>')
for rel in ("index.html", "in/index.html", "uk/pricing.html"):
    must_contain(rel, 'href="https://app.caegis.club/login" data-track="nav_sign_in" aria-label="Creator sign-in">Creator</a>',
                 'data-track="nav_partner_sign_in" aria-label="Partner sign-in or sign-up">Partner</a>',
                 'data-track="nav_partner_sign_in">Partner sign-in or sign-up</a>')
must_contain("sitemap.xml", "https://caegis.club/partners</loc>", "https://caegis.club/in/partners</loc>")
must_not("us/pricing.html", re.compile(r"₹"))
must_not("uk/pricing.html", re.compile(r"₹"))
must_not("pricing.html", re.compile(r"₹"))  # default is USD

for f in PUBLIC.rglob("*.html"):
    rel = f.relative_to(PUBLIC).as_posix()
    text = f.read_text(encoding="utf-8")
    leftovers = re.findall(r"\{\{[a-z0-9_.]+\}\}", text)
    if leftovers:
        ISSUES.append(f"{rel} leftovers {leftovers}")
    is_in = rel.startswith("in/")
    # India-only content (Hindi, ASCI, INR/₹, the India blog) never outside /in/
    if not is_in:
        must_not(rel, INDIA_ONLY, "India-only term outside /in/")
    must_not(rel, RETIRED, "retired or over-claiming coverage wording")
    # Per-region share image
    want = OG_IN if is_in else OG_DEFAULT
    for prop in ('property="og:image"', 'name="twitter:image"'):
        m = re.search(r"<meta " + prop + r' content="([^"]+)"', text)
        if not m or not m.group(1).endswith(want):
            ISSUES.append(f"{rel}: {prop} should be {want}, got {m.group(1) if m else None}")

# OG image files: both exist, differ, and the default artwork carries no India-only wording
og_files = {name: PUBLIC / "assets" / "img" / name for name in ("og-image.png", "og-image-in.png")}
for name, path in og_files.items():
    if not path.is_file():
        ISSUES.append(f"missing assets/img/{name}")
if all(p.is_file() for p in og_files.values()):
    digests = {hashlib.sha256(p.read_bytes()).hexdigest() for p in og_files.values()}
    if len(digests) != 2:
        ISSUES.append("og-image.png and og-image-in.png are identical")
for tag in OG_VARIANTS["og-image.png"]:
    if INDIA_ONLY.search(tag):
        ISSUES.append(f"default OG artwork tag {tag!r} is India-only (scripts/render_og.py)")

# The ASCI blog is an India article: served under /in/blog with an en-IN hreflang, never at /blog
for rel in ("in/blog/index.html", "in/blog/asci-influencer-guidelines-checklist/index.html"):
    must_contain(rel, 'hreflang="en-IN"', 'lang="en-IN"', OG_IN)
if (PUBLIC / "blog" / "asci-influencer-guidelines-checklist").exists():
    ISSUES.append("public/blog/asci-influencer-guidelines-checklist exists: India articles live under /in/blog/")
must_contain("in/index.html", 'href="/in/blog"')
# US/UK pages link to /blog only once a US/UK article is published (until then /blog redirects to the India blog)
if not (PUBLIC / "blog" / "index.html").exists():
    for rel in ("index.html", "us/index.html", "uk/index.html", "us/pricing.html"):
        must_not(rel, re.compile(r'href="/blog"'), "link to /blog with no US/UK article")

# Lead magnet: /checklist pages per region, PDFs present, US/UK editions never mention India/Hindi
for rel in ("checklist.html", "us/checklist.html", "uk/checklist.html", "us/checklist-thanks.html", "uk/checklist-thanks.html"):
    must_not(rel, BANNED, "Hindi/Devanagari")
must_contain("in/checklist.html", "ASCI", 'value="in" selected', "data-checklist-form")
for rel in ("checklist.html", "us/checklist.html", "uk/checklist.html"):
    must_not(rel, re.compile(r'<option value="in"'), "India edition offered outside /in/")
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
        m = re.search(r"India|Indian|Hindi|ASCI|SEBI|₹|Devanagari", md.read_text(encoding="utf-8"))
        if m:
            ISSUES.append(f"{md.name} mentions {m.group()!r}")
for code in ("IN", "US", "UK"):
    md = LM / f"checklist-{code}.md"
    if md.exists():
        m = RETIRED.search(md.read_text(encoding="utf-8"))
        if m:
            ISSUES.append(f"{md.name} contains retired coverage wording {m.group()!r}")
if "Disallow: /downloads/" not in read("robots.txt"):
    ISSUES.append("robots.txt should disallow /downloads/")

sm = read("sitemap.xml")
if "xhtml:link" not in sm or 'hreflang="en-GB"' not in sm:
    ISSUES.append("sitemap.xml missing hreflang annotations")

# privacy attribution on all privacy pages
for rel in ("privacy.html", "in/privacy.html", "us/privacy.html", "uk/privacy.html"):
    must_contain(rel, "db-ip.com", "CC BY 4.0")

must_contain("sitemap.xml", "https://caegis.club/refund</loc>", "https://caegis.club/us/refund</loc>")
must_contain("index.html", 'href="/refund">Refund policy</a>')
must_contain("us/pricing.html", 'href="/us/refund">Refund policy</a>')
for rel in ("refund.html", "us/refund.html", "uk/refund.html", "in/refund.html"):
    must_not(rel, re.compile(r"<mark>|\[(?:LEGAL|REGISTERED|DATE)"), "legal placeholder")
    must_contain(rel, "14 days", "hello@caegis.club", "Paddle.com", "Prices include tax", "Caegis Club (Srirama Srirama)")
for rel in ("terms.html", "us/terms.html", "uk/terms.html", "in/terms.html"):
    must_contain(rel, "Listed prices include applicable taxes", "Paddle.com is the Merchant of Record and collects and remits those taxes")
    must_not(rel, re.compile(r"Prices exclude applicable taxes"), "old exclude-tax wording")


if ISSUES:
    print("FAIL")
    for i in ISSUES:
        print(" -", i)
    sys.exit(1)
print("ok: regional copy, pricing, hreflang, tokens, India-only content, OG images, attribution")
