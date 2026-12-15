"""Regional marketing copy for the Caegis site.

Regions:
  in — India (ASCI, English + Indian languages, INR)
  us — United States (FTC Endorsement Guides, English, USD)
  uk — United Kingdom (ASA/CAP Code + CMA guidance, UK English, GBP)
  default — same copy as US (x-default / rest of world), unprefixed URLs

Pricing (documented for the parent report):
  India keeps the existing INR agency list (no currency conversions are shown), plus an
  Individual Creator launch price of ₹5,999/month (₹11,999 struck through) or ₹59,999/year,
  paid online through Razorpay.
  US list is the GTM plan international rate of ~1.5× the published USD
  approximations, then rounded: pilot $0–250, Starter $450, Pro $1,050,
  Enterprise from $2,700 per month. The creator launch price uses a clean
  USD point below Starter, at the same ~50% strike-through as India:
  $129 struck through to $69/month (not the 1.5× agency markup).
  UK is that USD list converted at £1 = $1.25 and rounded: pilot £0–200,
  Starter £350, Pro £850, Enterprise from £2,200 per month. Creator is
  £99 struck through to £55/month. All creator plans include up to 100
  video reviews a month; extras are agreed in the proposal, as with other tiers.
"""

from __future__ import annotations

import html

REGIONS = ("default", "in", "us", "uk")

# India Individual Creator Razorpay billing (shown on /in/pricing only).
# Subscription button IDs come from the Razorpay dashboard (Live, Active).
# The hosted one-month Payment Page is a small "no autopay" link under the button.
CREATOR_SUB_WIDGET_JS = "https://cdn.razorpay.com/static/widget/subscription-button.js"
CREATOR_SUB_MONTHLY_BUTTON_ID = "pl_U7I2GvjPhNKID1"  # plan_U7I06snOVIN9th ₹5,999/mo
CREATOR_SUB_YEARLY_BUTTON_ID = "pl_U7I4BpRcf8X1r0"  # plan_U7I0bIkkimpiSD ₹59,999/yr
CREATOR_PAY_IN_MONTHLY_PAGE = "https://rzp.io/rzp/caegis-creator-monthly"

# US and UK Individual Creator billing through Paddle (merchant of record). Client token is the
# public live_ token; checkout opens only on the approved domain caegis.club.
PADDLE_CLIENT_TOKEN = "live_06de36c07b5a7b1a3513ac26937"
PADDLE_PRICE_CREATOR = {
    "default": "pri_01m94qhw5960tsjgt7g5f84scw",  # USD $69/mo (root /pricing, US-style)
    "us": "pri_01m94qhw5960tsjgt7g5f84scw",
    "uk": "pri_01m94qjd3qx6h3prajmarmc0ns",  # GBP £55/mo
}
PADDLE_JS = "https://cdn.paddle.com/paddle/v2/paddle.js"
PADDLE_CHECKOUT_JS = "/assets/js/paddle-checkout.js?v=20261212a"


def paddle_enabled(region: str) -> bool:
    return bool(PADDLE_CLIENT_TOKEN.strip() and PADDLE_PRICE_CREATOR.get(region, "").strip())


def _paddle_scripts() -> str:
    token = html.escape(PADDLE_CLIENT_TOKEN.strip(), quote=True)
    return "\n                ".join(
        [
            f'<div id="paddle-boot" hidden data-paddle-token="{token}"></div>',
            f'<script src="{PADDLE_JS}" defer></script>',
            f'<script src="{PADDLE_CHECKOUT_JS}" defer></script>',
        ]
    )


def paddle_homepage_boot(region: str) -> str:
    """Load Paddle.js on the default payment link (https://caegis.club/) so ?_ptxn= opens checkout."""
    if region != "default" or not PADDLE_CLIENT_TOKEN.strip():
        return ""
    return _paddle_scripts()


def paddle_creator_pay_cta(region: str) -> str:
    """Subscribe button for the US/UK (and root) Creator card; opens Paddle overlay checkout."""
    if not paddle_enabled(region):
        return ""
    token = html.escape(PADDLE_CLIENT_TOKEN.strip(), quote=True)
    price = html.escape(PADDLE_PRICE_CREATOR[region].strip(), quote=True)
    amount = {"default": "$69", "us": "$69", "uk": "£55"}[region]
    prefix = {"default": "", "us": "/us", "uk": "/uk"}[region]
    success = html.escape(f"https://caegis.club{prefix}/payment-thanks", quote=True)
    return "\n                ".join(
        [
            '<div class="plan-pay-in">',
            f'<button type="button" class="btn btn-primary btn-block" data-paddle-token="{token}" '
            f'data-paddle-price="{price}" data-paddle-success="{success}" '
            f'data-track="cta_pricing_creator_subscribe">Subscribe: {amount}/month</button>',
            "</div>",
            _paddle_scripts(),
        ]
    )


def apply_paddle_cta(c: dict[str, str], region: str) -> None:
    """Add the Subscribe CTA on US/UK/root pricing only. India and all other wording stay as they are."""
    c["paddle_boot"] = paddle_homepage_boot(region)
    if region in ("default", "us", "uk") and paddle_enabled(region):
        c["creator_pay_cta"] = paddle_creator_pay_cta(region)
        c["trial_btn"] = "btn-outline"



def _rzp_subscription_form(button_id: str, plan: str) -> str:
    """Razorpay's subscription-button embed. main.js ticks the widget's single plan as soon as it renders
    (otherwise "Subscribe Now" does nothing until the visitor clicks the plan box) and counts Subscribe clicks."""
    bid = html.escape(button_id, quote=True)
    src = html.escape(CREATOR_SUB_WIDGET_JS, quote=True)
    return (
        f'<form class="rzp-sub-form" data-plan="{html.escape(plan, quote=True)}">'
        f'<script src="{src}" data-subscription_button_id="{bid}" '
        f'data-button_theme="brand-color" async></script>'
        f"</form>"
    )


CREATOR_IN_MONTHLY = "₹5,999"
CREATOR_IN_MONTHLY_WAS = "₹11,999"
CREATOR_IN_YEARLY = "₹59,999"
CREATOR_IN_YEARLY_PER_MONTH = "₹5,000"


def india_creator_price_block() -> str:
    """Monthly | Yearly toggle and the matching price for the India Creator card.

    Plain radio buttons: keyboard and screen-reader friendly, and the switch works without
    JavaScript (styles.css shows the [data-billing] elements of the checked option with :has()).
    """
    return "\n              ".join(
        [
            '<fieldset class="billing-toggle">',
            '  <legend class="sr-only">Billing period</legend>',
            '  <input type="radio" name="creator-billing" id="billing-monthly" value="monthly" checked>',
            '  <label for="billing-monthly">Monthly</label>',
            '  <input type="radio" name="creator-billing" id="billing-yearly" value="yearly">',
            '  <label for="billing-yearly">Yearly <span class="billing-save">2 months free</span></label>',
            "</fieldset>",
            '<p class="price" data-billing="monthly">',
            f'  <span class="was"><span class="sr-only">Was </span><s>{CREATOR_IN_MONTHLY_WAS}</s></span>',
            f'  <span class="amt">{CREATOR_IN_MONTHLY}</span>',
            '  <span class="per">/ month</span>',
            "</p>",
            '<p class="price" data-billing="yearly">',
            '  <span class="was">Billed once a year</span>',
            f'  <span class="amt">{CREATOR_IN_YEARLY}</span>',
            f'  <span class="per">/ year · {CREATOR_IN_YEARLY_PER_MONTH} a month</span>',
            "</p>",
        ]
    )


def india_creator_pay_cta() -> str:
    """The Razorpay subscription button for the billing period chosen on the India Creator card.

    Both embeds are in the page; styles.css shows only the selected one and restyles Razorpay's
    widget to match the card (its plan box is hidden: the card already shows the price, and
    main.js ticks the widget's plan so "Subscribe" works on the first click).
    """
    monthly_id = CREATOR_SUB_MONTHLY_BUTTON_ID.strip()
    yearly_id = CREATOR_SUB_YEARLY_BUTTON_ID.strip()
    if not monthly_id and not yearly_id:
        return ""
    parts = ['<div class="plan-pay-in">']
    if monthly_id:
        parts.append(f'<div class="plan-pay-option" data-billing="monthly">{_rzp_subscription_form(monthly_id, "monthly")}</div>')
    if yearly_id:
        parts.append(f'<div class="plan-pay-option" data-billing="yearly">{_rzp_subscription_form(yearly_id, "yearly")}</div>')
    page = CREATOR_PAY_IN_MONTHLY_PAGE.strip()
    if page:
        href = html.escape(page, quote=True)
        parts.append(
            f'<p class="plan-pay-note">Prefer not to set up autopay? <a href="{href}" target="_blank" rel="noopener" '
            'data-track="cta_pricing_creator_pay_one_month">Pay for one month</a></p>'
        )
    parts.append(
        '<p class="plan-pay-note">After you pay, your account is activated automatically: sign in at '
        '<a href="https://app.caegis.club/" data-track="nav_sign_in">app.caegis.club</a> with Google or the link we '
        "email you. On the free trial? Pay with the same email and it upgrades straight away.</p>"
    )
    parts.append("</div>")
    return "\n                ".join(parts)


def _standard_creator_price(c: dict[str, str]) -> str:
    return "\n              ".join(
        [
            '<p class="price">',
            f'  <span class="was"><span class="sr-only">Was </span><s>{c["price_creator_was"]}</s></span>',
            f'  <span class="amt">{c["price_creator_amt"]}</span>',
            f'  <span class="per">{c["price_creator_per"]}</span>',
            "</p>",
        ]
    )


# Path prefix for each region. "default" is the x-default (US-style) at the root.
PREFIX = {"default": "", "in": "/in", "us": "/us", "uk": "/uk"}
LANG = {"default": "en-US", "in": "en-IN", "us": "en-US", "uk": "en-GB"}
LOCALE = {"default": "en_US", "in": "en_IN", "us": "en_US", "uk": "en_GB"}
# Switcher highlight: default is the US-style global page.
SWITCHER = {"default": "us", "in": "in", "us": "us", "uk": "uk"}
HREFLANG = {
    "default": "x-default",
    "in": "en-IN",
    "us": "en-US",
    "uk": "en-GB",
}


def _ref(n: int, label: str, url: str) -> str:
    """A superscript [n] link to a numbered entry in the home page's Sources list."""
    return (f'<a class="ref" href="{url}" rel="noopener" target="_blank" title="{label}" '
            f'aria-label="Source {n}: {label}">[{n}]</a>')


def _source_li(n: int, label: str, url: str) -> str:
    return (f'          <li><span class="src-n">{n}.</span> '
            f'<a href="{url}" rel="noopener" target="_blank">{label}</a></li>')


# Home-page sources 1–6 are global and live in src/pages/index.html. Sources 7 and 8 back stats 3 and 4,
# and 9–11 the India-only cautionary tales. Every number on the page must point at one of these.
_SRC_US = [
    (7, "FTC: The Endorsement Guides — What People Are Asking",
     "https://www.ftc.gov/business-guidance/resources/ftcs-endorsement-guides-what-people-are-asking"),
    (8, "YouTube Help: Paid product placements, sponsorships and endorsements",
     "https://support.google.com/youtube/answer/154670"),
    (9, "FTC: FTC Warns Two Trade Associations and a Dozen Influencers About Social Media Posts (15 Nov 2023)",
     "https://www.ftc.gov/news-events/news/press-releases/2023/11/ftc-warns-two-trade-associations-dozen-influencers-about-social-media-posts-promoting-consumption"),
]
_SRC_UK = [
    (7, "ASA: Recognising ads — social media",
     "https://www.asa.org.uk/advice-online/recognising-ads-social-media.html"),
    (8, "CMA: Social media endorsements — guide for influencers and brands",
     "https://www.gov.uk/government/publications/social-media-endorsements-guide-for-influencers-and-brands"),
    (9, "ASA: Influencer Ad Disclosure on Social Media — Instagram and TikTok Report (May 2025)",
     "https://www.asa.org.uk/news/influencer-ad-disclosure-on-social-media-instagram-and-tiktok-report-2024.html"),
]
_SRC_IN = [
    (7, "afaqs: ASCI Annual Complaints Report 2024-25",
     "https://www.afaqs.com/news/advertising/offshore-betting-and-realty-emerge-as-the-most-violative-sectors-asci-9314896"),
    (8, "Digit: CCPA endorsement guidelines for influencers (Jan 2023)",
     "https://www.digit.in/news/general/influencers-may-be-liable-to-pay-50-lakhs-for-not-disclosing-sponsorships-66917.html"),
    (9, "Business Insider India: CarryMinati’s YouTube vs TikTok video removed (May 2020)",
     "https://www.businessinsider.in/entertainment/news/carry-minati-youtube-vs-tiktok-video-removed-for-violating-terms-of-service/articleshow/75749665.cms"),
    (10, "The Quint: why the roast video drew mass reports",
     "https://www.thequint.com/neon/gender/carryminati-tik-tok-vs-youtube-roast-video-removed-homophobia"),
    (11, "The Week: SEBI orders finfluencer ‘Baap of Chart’ to refund Rs 17 crore (Dec 2024)",
     "https://www.theweek.in/news/biz-tech/2024/12/03/why-sebi-ordered-finfluencer-baap-of-charts-to-refund-rs-17-crore-collected-from-investors.html"),
]


def _sources(entries: list[tuple[int, str, str]]) -> dict[str, str]:
    by_n = {n: (label, url) for n, label, url in entries}
    return {
        "sources_region": "\n".join(_source_li(n, label, url) for n, label, url in entries),
        **{f"ref{n}": _ref(n, *by_n[n]) for n in by_n},
    }


def _case(outcome: str, who: str, title: str, happened: str, flagged_title: str, flagged: list[str],
          limits: str, links: list[tuple[str, str]]) -> str:
    """One India-only cautionary-tale card, same markup as the global cards in src/pages/index.html."""
    items = "\n".join(f"                  <li>{f}</li>" for f in flagged)
    anchors = "\n".join(
        f'                <a href="{url}" rel="noopener" target="_blank">{label}</a>' for label, url in links)
    return f"""          <article class="case">
            <p class="case-meta"><span class="badge badge-critical">{outcome}</span> <span>{who}</span></p>
            <h3>{title}</h3>
            <p>{happened}</p>
            <div class="case-checks">
              <p class="case-checks-title">{flagged_title}</p>
              <ul class="ticks" role="list">
{items}
              </ul>
            </div>
            <p class="case-limit"><strong>What it cannot do:</strong> {limits}</p>
            <p class="case-links">
{anchors}
            </p>
          </article>
"""


_CASE_CARRY = _case(
    "Video removed", "CarryMinati · May 2020", "India’s most-liked video, gone in a week",
    "The ‘YouTube vs TikTok: The End’ roast became the most-liked YouTube video in India within days, with over "
    "6.7 million likes. YouTube removed it after mass reports; coverage tied the removal to the harassment and "
    "cyberbullying policy and to slurs in the video.",
    "Illustration: how a review treats content like this",
    ["Slurs and targeted insults in a transcript are flagged, each pinned to its timestamp",
     "Each flag cites the matching YouTube harassment or hate-speech rule from the policy library",
     "The report suggests cuts or rewording that would keep the joke without the slur"],
    "Caegis was not run on this video. Satire and roasts get a context review, not an automatic pass or fail, "
    "and a human still decides where the line is.",
    [("Business Insider India", _SRC_IN[2][2]), ("The Quint", _SRC_IN[3][2])],
)
_CASE_BAAP = _case(
    "Barred by regulator", "‘Baap of Chart’ (finfluencer) · Oct 2023 – Dec 2024", "A ₹17.2 crore refund order",
    "SEBI found that stock tips were given ‘under the guise’ of educational courses, with assured returns used to "
    "sell them. Its final order barred the finfluencer from the securities market for a year and ordered ₹17.2 "
    "crore refunded.",
    "What a review checks for",
    ["‘Guaranteed returns’ and similar claims in speech, captions and on-screen text",
     "ASCI’s rule that technical financial advice needs a disclosed qualification, such as SEBI registration",
     "Missing disclosure of the paid course behind the content"],
    "We review the content. Whether a business needs a SEBI registration is a legal question for a professional.",
    [("The Week", _SRC_IN[4][2])],
)


def _us() -> dict[str, str]:
    return {
        # Home meta
        "meta_title_home": "Caegis — pre-publish compliance for creator agencies",
        "meta_desc_home": "Caegis checks YouTube, Instagram and TikTok videos before they go live: policy risks, missing #ad disclosures, reused footage across clients. Disclosure wording is checked against FTC guidance, with timestamped findings and fixes.",
        # Pricing / demo meta
        "meta_title_pricing": "Pricing — Caegis plans for individual creators and agencies",
        "meta_desc_pricing": "An individual creator plan at a launch price, plus a 30-day design-partner pilot and agency plans. Prices in USD. Book a demo to get a proposal.",
        "meta_title_demo": "Book a demo or pilot — Caegis",
        "meta_desc_demo": "Tell us about your agency or channel and we’ll set up a demo or a 30-day pilot of Caegis, pre-publish compliance for YouTube, Instagram and TikTok.",
        # Layout
        "footer_blurb": "Pre-publish compliance for creators and creator agencies on YouTube, Instagram and TikTok.",
        "footer_fine": "Caegis gives automated, heuristic guidance. It is not legal advice and cannot guarantee that a platform will not remove, restrict, demonetize or strike content.",
        "footer_built_for": "For US agencies",
        "footer_affiliate": "YouTube, Instagram and TikTok are trademarks of their respective owners. Caegis is not affiliated with or endorsed by Google, YouTube, Meta, Instagram, TikTok or the FTC.",
        "geo_attribution": "Approximate country detection on this site uses IP geolocation data created by DB-IP, available from <a href=\"https://db-ip.com/\" rel=\"noopener\" target=\"_blank\">db-ip.com</a>, licensed under <a href=\"https://creativecommons.org/licenses/by/4.0/\" rel=\"noopener\" target=\"_blank\">CC BY 4.0</a>.",
        # Hero
        "hero_point_disclosure": "Disclosure wording checked against FTC guidance, cited to the FTC’s own pages",
        "hero_lang_point": "Shorts, Reels, TikToks and long-form, up to 30 minutes",
        # Platforms named in shared copy (India keeps YouTube and Instagram: TikTok is blocked there)
        "hero_pill": "Pre-publication review for Shorts, Reels, TikTok and long-form",
        "platforms": "YouTube, Instagram and TikTok",
        "cg_platforms": "YouTube Community Guidelines, Instagram/Meta Community Standards and TikTok Community Guidelines",
        "creator_formats": "Shorts, Reels, TikToks and long-form uploads",
        "faq_import_tiktok": " For TikTok, upload the file you are about to post.",
        "faq_tiktok": "Yes. Caegis checks TikTok videos against TikTok’s Community Guidelines, its Branded Content Policy (including the industries TikTok does not allow in branded content, and those that need a TikTok-approved brand) and its Creator Rewards rules. Account import covers YouTube and Instagram, so for TikTok you upload the file you are about to post.",
        # Example report: first audience market shown in the disclosure row ("Sponsored" is clear under FTC guidance)
        "rp_market1": "US (FTC)",
        # Why it matters: the regulator card (4 shifts) and its sources
        "shift3_title": "Regulators look at creators too",
        "shift3_body": "In the US, the FTC can take action against advertisers, agencies and endorsers for deceptive endorsements, including a hidden or easy-to-miss #ad disclosure.",
        # Cautionary tales that are India-only stories (empty elsewhere)
        "case_carry": "",
        "case_baap": "",
        # Features / audiences
        "w_licences": "licenses",
        "w_licence": "license",
        "feat_markets": "Choose one or more audience markets — the US or the UK. Each adds that market’s advisory guidance — the FTC, or the ASA, CAP and CMA — and its view of which labels are clear, cited to official pages. Advisory, not legal advice.",
        "aud_fin_p2": "Health-claims and earnings guidance from the FTC pack",
        "aud_fin_p3": "Each finding cited to the official rule",
        # Stats 3 and 4 (1–2 are global). US/UK cite [9]; India cites [7] and [8] (see copy_for).
        "stat3_v": "$50,120",
        "stat3_p": "per violation: the civil penalty the FTC told influencers they could face for future failures to disclose a paid relationship.",
        "stat4_v": "12",
        "stat4_p": "health influencers, plus two trade groups, got FTC warning letters in one day over unclear or missing paid-post disclosures.",
        # Why it matters: automated-enforcement card
        "problem_enforcement": "Platform systems match pixels and audio. They don’t read your license email, your intent or your fair-use argument.",
        # How it works
        "how_read": "Speech is transcribed, key frames are sampled scene by scene, and on-screen text, handles, watermarks and logos are read.",
        "how_rules": "Deterministic checks plus an AI review that can only cite a versioned rule library written from official YouTube, Instagram, Meta and TikTok pages, plus a US pack of FTC guidance (Disclosures 101, the Endorsement Guides and their FAQ, the rule on fake reviews and testimonials, health-claims and earnings guidance, and advertising to children) that applies when the US is one of the review’s audience markets. Community-guidelines risk flags are raised from speech, on-screen text, captions and hashtags. Uncited findings are discarded.",
        # Features
        # Built-for
        "built_kicker": "For US agencies",
        "built_title": "Creator compliance starts with a clear #ad, brand-safety and the FTC Endorsement Guides.",
        "built_body": "US agencies ship sponsored YouTube, Instagram and TikTok content under the FTC Endorsement Guides and platform paid-promotion rules. A missing or buried disclosure, or the same clip used for two clients, is a brand-safety problem as well as a policy one. Caegis checks the video before it is published and cites the rule it relates to.",
        "built_li1": "Disclosure checks for #ad, Paid partnership and buried or missing labels",
        "built_li2": "A US pack of 9 FTC rules: Disclosures 101, the Endorsement Guides and FAQ, the fake-reviews rule, health-claims and earnings guidance, and advertising to children",
        "built_li3": "Brand-safety and platform-policy risk on YouTube, Instagram and TikTok",
        "built_li4": "Repost matching across clients, a rights ledger and appeal evidence packs",
        "market_in_p": "Platform-policy checks plus India’s ad-disclosure guidance, for agencies and creators in India.",
        "market_in_badge": "Available",
        "market_us_p": "YouTube, Instagram &amp; TikTok policy checks, #ad wording checked against FTC guidance, brand-safety, repost matching, rights ledger and evidence packs.",
        "market_us_badge": "Available",
        "market_uk_p": "YouTube, Instagram &amp; TikTok policy checks, ad labels checked against ASA, CAP and CMA guidance, repost matching, rights ledger and evidence packs.",
        "market_uk_badge": "Available",
        # Compare
        "compare_speech": "Transcribed in English or Spanish, each issue timestamped",
        "compare_disclosure": "Checked against FTC guidance and platform rules for the audience markets you choose, cited",
        "compare_licences_th": "Licenses &amp; permissions",
        # Scenarios
        "scn_buried": "The FTC Endorsement Guides say disclosures must be clear and conspicuous — a #ad buried in a hashtag stack is easy to miss.",
        "scn_licence_fix": "Flagged as third-party broadcast footage. Record the license in the ledger, or cut the segment.",
        # FAQ
        "faq_youtube": "No — use both. YouTube’s checks look for Content ID matches and ad suitability after you upload, on YouTube only. Caegis runs before upload, covers Instagram and TikTok as well as YouTube, and also checks community guidelines, sponsorship disclosure, claims and your own licenses.",
        "faq_citations": "From a versioned library of 90 rules, each written from an official page that was read and dated: YouTube, Instagram, Meta and TikTok policies, plus advertising-regulator packs for the US (FTC) and the UK (ASA, CAP and CMA) that apply to the audience markets you choose for a review. The AI can only cite rules in that library; anything it can’t tie to a rule is thrown away.",
        "faq_extra": """          <details>
            <summary>Do you check FTC Endorsement Guides and #ad disclosures?</summary>
            <p>Yes. When the US is one of a review’s audience markets, disclosure wording is checked against the FTC guidance in the US pack — Disclosures 101, the Endorsement Guides and their FAQ, and the rule on fake reviews and testimonials — and each finding cites the FTC’s page. You choose the markets; Caegis doesn’t decide which country’s rules apply to you, can’t see whether a platform’s paid-partnership setting is switched on, and isn’t legal advice.</p>
          </details>""",
        "cta_band_p": "We work with agencies and individual creators in the US and the UK.",
        # Pricing
        "pricing_lead": "Individual creators can start on a monthly launch price. Agencies typically begin with a 30-day pilot on a dedicated instance. Plans are confirmed in a written proposal — there’s no self-serve checkout yet.",
        "creator_pay_cta": "",
        "trial_btn": "btn-primary",
        "trial_upgrade": "When you want the full plan, talk to us and we’ll move your account onto it.",
        "pricing_faq_pay": "By invoice, once your proposal is agreed. There is no card checkout on this site.",
        "price_cg_li": "YouTube, Instagram/Meta and TikTok community-guideline risk flags",
        "price_creator_was": "$129",
        "price_creator_amt": "$69",
        "price_creator_per": "/ month",
        "price_creator_alt": "Launch price, USD list, confirmed in your proposal",
        "price_creator_li3": "Ad-disclosure checks against platform rules and FTC guidance",
        "price_pilot_amt": "$0–250",
        "price_pilot_per": "for 30 days",
        "price_pilot_alt": "USD list, confirmed in your proposal",
        "price_starter_amt": "$450",
        "price_starter_per": "/ month",
        "price_starter_alt": "USD list, confirmed in your proposal",
        "price_starter_li3": "Ad-disclosure checks against platform rules and FTC guidance",
        "price_pro_amt": "$1,050",
        "price_pro_per": "/ month",
        "price_pro_alt": "USD list, confirmed in your proposal",
        "price_ent_amt": "Custom",
        "price_ent_per": "from $2,700 / month",
        "price_ent_alt": "USD list, annual, confirmed in your proposal",
        "pricing_notes": "<strong>Notes.</strong> Prices are in USD and are confirmed in a written proposal; there is no self-serve checkout yet. Review volumes are indicative and agreed per proposal. Optional paid lookups (music identification, web image search) are off by default and discussed separately. Pricing may change while we’re in the pilot phase.",
        "pricing_faq_rules_q": "Do you support FTC disclosure rules?",
        "pricing_faq_rules_a": "Yes, as a US market pack: when the US is one of a review’s audience markets, disclosure wording is checked against FTC guidance (Disclosures 101, the Endorsement Guides and their FAQ, the fake-reviews rule) and cited to the FTC’s pages — alongside platform-policy and community-guidelines checks, repost matching, the rights ledger and evidence packs. It is guidance, not legal advice.",
        # Demo
        "demo_lead": "Share a few details and we’ll reply within two business days to set up a 30-minute walkthrough or a 30-day pilot.",
        "demo_placeholder": "e.g. sponsored Reels for 20 beauty creators, FTC #ad checks",
        "demo_country_in_sel": "",
        # India stays off the US, UK and default pages (build.py fails the build otherwise).
        "demo_country_in_option": "",
        "regulators_line": "Regulators in the US and the UK hold advertisers responsible too.",
        "markets_choose": "Choose who you’re posting for — the US, the UK, or both",
        "markets_list": "the US or the UK",
        "demo_country_us_sel": " selected",
        "demo_country_gb_sel": "",
        "thanks_lead": "We’ll reply within two business days. If it’s urgent, email <a href=\"mailto:hello@caegis.club\">hello@caegis.club</a>.",
        "thanks_home": "Back to home",
    }


def _uk(base: dict[str, str]) -> dict[str, str]:
    c = dict(base)
    c.update({
        "meta_title_home": "Caegis — pre-publish compliance for creator agencies",
        "meta_desc_home": "Caegis checks YouTube, Instagram and TikTok videos before they go live: policy risks, missing ad disclosures, reused footage across clients. Ad labels are checked against ASA, CAP and CMA guidance, with timestamped findings and fixes.",
        "meta_title_pricing": "Pricing — Caegis pilot programme and agency plans",
        "meta_desc_pricing": "Start with a 30-day design-partner pilot, then move to an agency plan. Prices in GBP. Book a pilot to get a proposal.",
        "footer_built_for": "For UK agencies",
        "footer_fine": "Caegis gives automated, heuristic guidance. It is not legal advice and cannot guarantee that a platform will not remove, restrict, demonetise or strike content.",
        "footer_affiliate": "YouTube, Instagram and TikTok are trademarks of their respective owners. Caegis is not affiliated with or endorsed by Google, YouTube, Meta, Instagram, TikTok, the ASA or the CMA.",
        "hero_point_disclosure": "Ad-label wording checked against ASA, CAP and CMA guidance, cited to their own pages",
        "shift3_body": "In the UK, the ASA can rule against hidden advertising under the CAP Code, and the CMA can take enforcement action where an ad is not obviously identifiable.",
        "w_licences": "licences",
        "w_licence": "licence",
        "aud_fin_p2": "Filters and before-and-after guidance from the UK pack",
        "stat3_v": "34%",
        "stat3_p": "of the influencer ads the ASA analysed carried no ad disclosure at all, across Instagram and TikTok.",
        "stat4_v": "57%",
        "stat4_p": "of those ads stuck to the ASA’s disclosure rules. The rest had no label, or wording that didn’t make the ad clear.",
        "problem_enforcement": "Platform systems match pixels and audio. They don’t read your licence email, your intent or your fair-dealing argument.",
        "how_rules": "Deterministic checks plus an AI review that can only cite a versioned rule library written from official YouTube, Instagram, Meta and TikTok pages, plus a UK pack (ASA guidance on recognising ads, the ASA/CAP/CMA influencers’ guide, CAP Code section 2, CMA guidance for content creators, affiliate links, filters and before-and-after images, and age-restricted ads) that applies when the UK is one of the review’s audience markets. Community-guidelines risk flags are raised from speech, on-screen text, captions and hashtags. Uncited findings are discarded.",
        "built_kicker": "For UK agencies",
        "built_title": "Creator compliance in the UK starts with the ASA/CAP Code and CMA guidance.",
        "built_body": "UK agencies publish sponsored YouTube, Instagram and TikTok content under the ASA/CAP Code and CMA guidance: advertising must be obviously identifiable as advertising. A missing or buried ad label, or the same clip used for two clients, is a problem for the brand as well as the creator. Caegis checks the video before it is published and cites the rule it relates to.",
        "built_li1": "Disclosure checks for Ad, Advertisement, Gifted and buried or missing labels",
        "built_li2": "A UK pack of 8 rules from the ASA, CAP and CMA: recognising ads, the influencers’ guide, CAP Code section 2, affiliate links, filters and age-restricted ads",
        "built_li3": "Platform-policy risk on YouTube, Instagram and TikTok",
        "built_li4": "Repost matching across clients, a rights ledger and appeal evidence packs",
        "market_us_p": "YouTube, Instagram &amp; TikTok policy checks, #ad wording checked against FTC guidance, repost matching, rights ledger and evidence packs.",
        "market_us_badge": "Available",
        "market_uk_p": "YouTube, Instagram &amp; TikTok policy checks, ad labels checked against ASA, CAP and CMA guidance, repost matching, rights ledger and evidence packs.",
        "market_uk_badge": "Available",
        "compare_disclosure": "Checked against ASA, CAP and CMA guidance and platform rules for the audience markets you choose, cited",
        "compare_licences_th": "Licences &amp; permissions",
        "scn_buried": "The CAP Code requires advertising to be obviously identifiable — a disclosure buried among hashtags may not count.",
        "scn_licence_fix": "Flagged as third-party broadcast footage. Record the licence in the ledger, or cut the segment.",
        "faq_youtube": "No — use both. YouTube’s checks look for Content ID matches and ad suitability after you upload, on YouTube only. Caegis runs before upload, covers Instagram and TikTok as well as YouTube, and also checks community guidelines, sponsorship disclosure, claims and your own licences.",
        "faq_citations": "From a versioned library of 90 rules, each written from an official page that was read and dated: YouTube, Instagram, Meta and TikTok policies, plus advertising-regulator packs for the US (FTC) and the UK (ASA, CAP and CMA) that apply to the audience markets you choose for a review. The AI can only cite rules in that library; anything it can’t tie to a rule is thrown away.",
        "faq_extra": """          <details>
            <summary>Do you check the ASA/CAP Code and CMA guidance?</summary>
            <p>Yes. When the UK is one of a review’s audience markets, ad labels are checked against the UK pack — ASA guidance on recognising ads, the ASA/CAP/CMA influencers’ guide, CAP Code section 2 and CMA guidance for content creators — and each finding cites the official page. You choose the markets; Caegis doesn’t decide which country’s rules apply to you, can’t see whether a platform’s paid-partnership setting is switched on, and isn’t legal advice.</p>
          </details>""",
        "cta_band_p": "We work with agencies and individual creators in the UK and the US.",
        "price_creator_was": "£99",
        "price_creator_amt": "£55",
        "price_creator_alt": "Launch price, GBP list, confirmed in your proposal",
        "price_creator_li3": "Ad-disclosure checks against platform rules and ASA, CAP and CMA guidance",
        "price_pilot_amt": "£0–200",
        "price_pilot_alt": "GBP list, confirmed in your proposal",
        "price_starter_amt": "£350",
        "price_starter_alt": "GBP list, confirmed in your proposal",
        "price_starter_li3": "Ad-disclosure checks against platform rules and ASA, CAP and CMA guidance",
        "price_pro_amt": "£850",
        "price_pro_alt": "GBP list, confirmed in your proposal",
        "price_ent_per": "from £2,200 / month",
        "price_ent_alt": "GBP list, annual, confirmed in your proposal",
        "pricing_notes": "<strong>Notes.</strong> Prices are in GBP and exclude VAT. They are confirmed in a written proposal; there is no self-serve checkout yet. Review volumes are indicative and agreed per proposal. Optional paid lookups (music identification, web image search) are off by default and discussed separately. Pricing may change while we’re in the pilot phase.",
        "pricing_faq_rules_q": "Do you support ASA/CAP and CMA rules?",
        "pricing_faq_rules_a": "Yes, as a UK market pack: when the UK is one of a review’s audience markets, ad labels are checked against ASA, CAP and CMA guidance (recognising ads, the influencers’ guide, CAP Code section 2, CMA guidance for content creators) and cited to the official pages — alongside platform-policy and community-guidelines checks, repost matching, the rights ledger and evidence packs. It is guidance, not legal advice.",
        "demo_lead": "Share a few details and we’ll reply within two working days to set up a 30-minute walkthrough or a 30-day pilot.",
        "demo_placeholder": "e.g. sponsored Reels for 20 beauty creators, ASA/CAP ad labels",
        "demo_country_us_sel": "",
        "demo_country_gb_sel": " selected",
        "thanks_lead": "We’ll reply within two working days. If it’s urgent, email <a href=\"mailto:hello@caegis.club\">hello@caegis.club</a>.",
    })
    return c


def _in(base: dict[str, str]) -> dict[str, str]:
    c = dict(base)
    c.update({
        "meta_title_home": "Caegis — pre-publish compliance for creator agencies",
        "meta_desc_home": "Caegis checks YouTube and Instagram videos before they go live: policy risks, missing ad disclosures, reused footage across clients. English, Spanish, Hindi, Tamil, Telugu, Malayalam and Kannada, with disclosure checked against ASCI and Department of Consumer Affairs guidance, and timestamped findings and fixes.",
        "meta_title_pricing": "Pricing — Caegis plans for individual creators and agencies",
        "meta_desc_pricing": "An individual creator plan at a launch price of ₹5,999 a month, plus a 30-day design-partner pilot and agency plans. Prices in INR with approximate USD equivalents. Book a demo to get a proposal.",
        "footer_blurb": "Pre-publish compliance for creators and creator agencies. Built in India for YouTube and Instagram.",
        "footer_fine": "Caegis gives automated, heuristic guidance. It is not legal advice and cannot guarantee that a platform will not remove, restrict, demonetise or strike content.",
        "footer_built_for": "India-first",
        "footer_affiliate": "YouTube and Instagram are trademarks of their respective owners. Caegis is not affiliated with or endorsed by Google, YouTube, Meta, Instagram or ASCI.",
        "hero_point_disclosure": "Disclosure checks against ASCI’s influencer guidelines and the Department of Consumer Affairs know-hows",
        "hero_lang_point": "English, Español, हिन्दी, தமிழ், తెలుగు, മലയാളം, ಕನ್ನಡ, up to 30 minutes",
        "hero_pill": "Pre-publication review for Shorts, Reels and long-form",
        "platforms": "YouTube and Instagram",
        "cg_platforms": "YouTube Community Guidelines and Instagram/Meta Community Standards",
        "creator_formats": "Shorts, Reels and long-form uploads",
        "faq_import_tiktok": "",
        "price_cg_li": "YouTube Community Guidelines and Instagram/Meta Community Standards risk flags",
        "faq_tiktok": "For audiences outside India, yes. TikTok has been blocked in India since June 2020, so a TikTok review that includes India as a market says the post will not reach viewers there. For the US and the UK, Caegis checks TikTok videos against TikTok’s Community Guidelines, its Branded Content Policy and its Creator Rewards rules; upload the file you are about to post.",
        "rp_market1": "India (ASCI)",
        "shift3_title": "Regulators fine creators, not just brands",
        "shift3_body": "India’s consumer protection authority can fine endorsers up to ₹10 lakh for a first misleading endorsement and ₹50 lakh for repeats, and bar them from endorsing.",
        "case_carry": _CASE_CARRY,
        "case_baap": _CASE_BAAP,
        "w_licences": "licences",
        "w_licence": "licence",
        "feat_markets": "Choose one or more audience markets — India, the US or the UK. Each adds that regulator’s advisory guidance — ASCI and the Department of Consumer Affairs, the FTC, or the ASA, CAP and CMA — and its view of which labels are clear, cited to official pages. Advisory, not legal advice.",
        "aud_fin_p2": "Qualification-disclosure reminders",
        "aud_fin_p3": "English and five Indian languages",
        "stat3_v": "98%",
        "stat3_p": "of the 1,015 influencer ads ASCI investigated in 2024-25 had to be modified.",
        "stat4_v": "₹50 lakh",
        "stat4_p": "maximum CCPA penalty for repeat misleading endorsements, plus a ban on endorsing of up to 3 years.",
        "problem_enforcement": "Platform systems match pixels and audio. They don’t read your licence email, your intent or your fair-use argument.",
        "how_read": "Speech is transcribed in English, Spanish, Hindi, Tamil, Telugu, Malayalam or Kannada, key frames are sampled scene by scene, and on-screen text, handles, watermarks and logos are read.",
        "how_rules": "Deterministic checks plus an AI review that can only cite a versioned library of 90 rules written from official pages: YouTube, Instagram, Meta and TikTok policies plus an India pack (ASCI’s influencer and health &amp; wellness guidelines, the Department of Consumer Affairs “Endorsements Know-hows”, the CCPA’s 2022 misleading-ads guidelines and SEBI’s finfluencer circular), with US (FTC) and UK (ASA, CAP, CMA) packs when you also review for those audiences. Community-guidelines risk flags are raised from speech, on-screen text, captions and hashtags. Uncited findings are discarded.",
        "built_kicker": "India-first",
        "built_title": "Influencer-compliance tools are mostly built around US rules. Caegis starts with India.",
        "built_body": "Indian agencies publish in English, Hinglish and India’s regional languages, under ASCI’s influencer guidelines and the CCPA’s endorsement rules. A tool built only for English and US rules won’t look for a “विज्ञापन” label on screen or a sponsor named in Hindi speech. Caegis reads both languages and cites the Indian guidance alongside platform policy.",
        "built_li1": "Speech recognition and on-screen text reading in Hindi, Tamil, Telugu, Malayalam and Kannada",
        "built_li2": "An India pack of 5 rules: ASCI’s influencer and health guidelines, the Department of Consumer Affairs know-hows, the CCPA’s misleading-ads guidelines and SEBI’s finfluencer circular",
        "built_li3": "Claims checks that matter in India — e.g. “guaranteed returns” in finance content, cure claims in health and beauty",
        "built_li4": "Broadcaster, studio and label logos and names flagged as third-party rights signals",
        "market_in_p": "Platform policy + ASCI and Department of Consumer Affairs disclosure guidance, in English and five Indian languages.",
        "market_in_badge": "Available",
        "market_us_p": "YouTube, Instagram &amp; TikTok policy checks, #ad wording checked against FTC guidance, repost matching, rights ledger and evidence packs.",
        "market_us_badge": "Available",
        "market_uk_p": "Platform policy checks, ad labels checked against ASA, CAP and CMA guidance, repost matching, rights ledger and evidence packs.",
        "market_uk_badge": "Available",
        "compare_speech": "Transcribed in English, Spanish or five Indian languages, each issue timestamped",
        "compare_disclosure": "Checked against ASCI and platform rules, cited",
        "compare_licences_th": "Licences &amp; permissions",
        "scn_buried": "ASCI says disclosure buried among hashtags doesn’t count.",
        "scn_licence_fix": "Flagged as third-party broadcast footage. Record the licence in the ledger, or cut the segment.",
        "faq_youtube": "No — use both. YouTube’s checks look for Content ID matches and ad suitability after you upload, on YouTube only. Caegis runs before upload, covers Instagram as well as YouTube, and also checks community guidelines, sponsorship disclosure, claims and your own licences.",
        "faq_citations": "From a versioned library of 90 rules, each written from an official page that was read and dated: YouTube, Instagram, Meta and TikTok policies, plus advertising-regulator packs for India (ASCI, the Department of Consumer Affairs, the CCPA and SEBI), the US (FTC) and the UK (ASA, CAP and CMA) that apply to the audience markets you choose for a review. The AI can only cite rules in that library; anything it can’t tie to a rule is thrown away.",
        "faq_extra": """          <details>
            <summary>Which Indian languages do you support?</summary>
            <p>Hindi, Tamil, Telugu, Malayalam and Kannada, as well as English: speech, captions and on-screen text, with evidence quoted in the original script. The rule-based keyword checks are written for English and Hindi; in the other languages the AI review covers claims and wording, and the word for “advertisement” is recognised as a disclosure label. Spanish is supported too, with its own keyword checks for claims, community-guideline wording and disclosure labels such as “publicidad”.</p>
          </details>
          <details>
            <summary>We also post for US or UK audiences. Does it check their rules?</summary>
            <p>Yes. Choose the US or the UK as one of a review’s audience markets and disclosure wording is also checked against the FTC pack (US) or the ASA, CAP and CMA pack (UK), and cited to those regulators’ pages — alongside platform-policy and community-guidelines checks, repost matching, the rights ledger and evidence packs. You choose the markets; Caegis doesn’t decide which country’s rules apply to you.</p>
          </details>""",
        "cta_band_p": "We work with agencies and individual creators in India, the US and the UK.",
        "price_creator_was": "₹11,999",
        "price_creator_amt": "₹5,999",
        "price_creator_per": "/ month",
        "price_creator_alt": "",
        "price_creator_li3": "Policy and ad-disclosure checks, English + 5 Indian languages",
        "price_pilot_amt": "₹0–15,000",
        "price_pilot_alt": "",
        "price_starter_amt": "₹25,000",
        "price_starter_alt": "",
        "price_starter_li3": "Policy &amp; ad-disclosure checks, English + 5 Indian languages",
        "price_pro_amt": "₹60,000",
        "price_pro_alt": "",
        "price_ent_per": "from ₹1.5 lakh / month",
        "price_ent_alt": "Annual agreement",
        "pricing_lead": "Individual creators can pay online via Razorpay — Monthly at ₹5,999, or Yearly at ₹59,999 (2 months free). Agencies typically begin with a 30-day pilot on a dedicated instance; agency plans are by invoice once your proposal is agreed.",
        "creator_pay_cta": india_creator_pay_cta(),
        "trial_btn": "btn-outline",
        "trial_upgrade": "When you want more, subscribe on the pricing page with the same email and your account upgrades straight away.",
        "pricing_faq_pay": "Individual creators can pay online via Razorpay (monthly or yearly). Agency plans are by invoice once your proposal is agreed.",
        "pricing_notes": "<strong>Notes.</strong> Agency INR prices exclude GST; the Individual Creator price is the amount charged at checkout. Individual creators can pay online via Razorpay (Monthly — ₹5,999/mo or Yearly — ₹59,999/yr, 2 months free). Agency plans are by invoice once your proposal is agreed. Review volumes are indicative and agreed per proposal. Optional paid lookups (music identification, web image search) are off by default and discussed separately. Pricing may change while we’re in the pilot phase.",
        "pricing_faq_rules_q": "Do you support US and UK rules?",
        "pricing_faq_rules_a": "Yes, as market packs: choose the US or the UK as one of a review’s audience markets and disclosure wording is also checked against FTC guidance (US) or ASA, CAP and CMA guidance (UK) and cited to those regulators’ pages, alongside platform-policy and community-guidelines checks, repost matching, the rights ledger and evidence packs.",
        "demo_lead": "Share a few details and we’ll reply within two working days to set up a 30-minute walkthrough or a 30-day pilot.",
        "demo_placeholder": "e.g. sponsored Reels for 20 beauty creators, Hindi + English",
        "demo_country_us_sel": "",
        "demo_country_in_sel": " selected",
        "demo_country_in_option": '                  <option value="IN" selected>India</option>\n',
        "regulators_line": "Regulators in India, the US and the UK hold advertisers responsible too.",
        "markets_choose": "Choose who you’re posting for — India, the US, the UK, or several",
        "markets_list": "India, the US or the UK",
        "thanks_lead": "We’ll reply within two working days. If it’s urgent, email <a href=\"mailto:hello@caegis.club\">hello@caegis.club</a>.",
    })
    return c


_CHECKLIST_PDF = "/downloads/caegis-influencer-disclosure-checklist-2026-{slug}.pdf"


def _checklist(region: str) -> dict[str, str]:
    """Copy for the lead-magnet pages (/checklist and /checklist-thanks)."""
    ed = "us" if region == "default" else region
    sel = {k: (" selected" if k == ed else "") for k in ("in", "us", "uk")}
    base = {
        "checklist_ed_in_sel": sel["in"],
        "checklist_ed_us_sel": sel["us"],
        "checklist_ed_uk_sel": sel["uk"],
        # The India edition (ASCI/CCPA) is offered only on /in/; other regions link to it via the region switcher.
        "checklist_ed_in_option": ("" if region != "in" else '                <option value="in"' + sel["in"] + '>India — ASCI &amp; CCPA</option>\n'),
        "checklist_pdf": _CHECKLIST_PDF.format(slug={"in": "india", "us": "us", "uk": "uk"}[ed]),
    }
    if ed == "in":
        base.update({
            "meta_title_checklist": "Free 2026 Influencer Disclosure Checklist (India) — Caegis",
            "meta_desc_checklist": "A free two-page, pre-publish checklist for creator agencies in India, built on the ASCI influencer guidelines and the CCPA endorsement rules. Download the PDF.",
            "checklist_kicker": "Free checklist · India edition",
            "checklist_lead": "A two-page checklist your team can run on every creator post before it goes live — built on the ASCI influencer guidelines and the CCPA / Department of Consumer Affairs endorsement rules.",
            "checklist_li1": "When a post needs a label — payment, free product, barter, affiliate, family or employment",
            "checklist_li2": "ASCI-approved labels, Hindi or English, and where to put them: captions, stories, Reels, video timings, live",
            "checklist_li3": "Finance and health influencer qualifications, crypto disclaimers, real-money gaming and surrogate ads",
            "checklist_li4": "A 10-point pre-publish quick check and what records to keep",
            "checklist_edition_name": "India edition",
        })
    elif ed == "uk":
        base.update({
            "meta_title_checklist": "Free 2026 Influencer Disclosure Checklist (UK) — Caegis",
            "meta_desc_checklist": "A free two-page, pre-publish checklist for creator agencies in the UK, built on the CAP Code, ASA/CMA influencer guidance and the DMCC Act 2024. Download the PDF.",
            "checklist_kicker": "Free checklist · UK edition",
            "checklist_lead": "A two-page checklist your team can run on every creator post before it goes live — built on the CAP Code, the ASA/CMA influencers’ guide and the DMCC Act 2024.",
            "checklist_li1": "When content is an ad — paid, gifted, affiliate, own brand, family or friends",
            "checklist_li2": "Labels the ASA and CMA accept (and the ones they don’t), and where to put them",
            "checklist_li3": "Alcohol, gambling, financial promotions, food and medicines rules, plus fake-review bans",
            "checklist_li4": "A 10-point pre-publish quick check and what records to keep",
            "checklist_edition_name": "UK edition",
        })
    else:
        base.update({
            "meta_title_checklist": "Free 2026 Influencer Disclosure Checklist (US) — Caegis",
            "meta_desc_checklist": "A free two-page, pre-publish checklist for creator agencies, built on the FTC Endorsement Guides and the FTC rule on consumer reviews and testimonials. Download the PDF.",
            "checklist_kicker": "Free checklist · US edition",
            "checklist_lead": "A two-page checklist your team can run on every creator post before it goes live — built on the FTC Endorsement Guides, “Disclosures 101” and the FTC rule on consumer reviews and testimonials.",
            "checklist_li1": "What counts as a material connection — payment, free product, affiliate links, family or employment",
            "checklist_li2": "Label wording that works, and placement for captions, stories, video and live streams",
            "checklist_li3": "Why paid-partnership tools may not be enough, plus claims, health and kids’ content",
            "checklist_li4": "A 10-point pre-publish quick check and what records to keep",
            "checklist_edition_name": "US edition",
        })
    return base


def _market_card(code: str, name: str, text: str, badge: str) -> str:
    return (
        '          <article class="market">\n'
        f'            <p class="market-code" aria-hidden="true">{code}</p>\n'
        f'            <div><h3>{name}</h3><p>{text}</p><span class="badge badge-success">{badge}</span></div>\n'
        "          </article>"
    )


def _market_cards(region: str, c: dict[str, str]) -> str:
    """Market cards for the home page. Only /in/ shows India; each market leads on its own site."""
    cards = {
        "in": _market_card("IN", "India", c["market_in_p"], c["market_in_badge"]),
        "us": _market_card("US", "United States", c["market_us_p"], c["market_us_badge"]),
        "uk": _market_card("UK", "United Kingdom", c["market_uk_p"], c["market_uk_badge"]),
        "all": _market_card(
            "ALL",
            "Everywhere else",
            "YouTube, Instagram &amp; TikTok policy checks apply wherever you post. Regulator guidance is available "
            "for the US and the UK.",
            "Available",
        ),
    }
    order = {"in": ("in", "us", "uk"), "us": ("us", "uk"), "uk": ("uk", "us"), "default": ("us", "uk", "all")}[region]
    return "\n".join(cards[k] for k in order)


def _partner(region: str) -> dict[str, str]:
    """Caegis Club partner programme copy that changes by region (currency, tax, disclosure rules).

    Commission is a share of what Caegis receives after tax and payment fees. Example earnings use the
    creator plan's net amount (India ₹5,999 incl. GST less Razorpay ≈ ₹4,940; US $69 less Paddle ≈ $65;
    UK £55 less Paddle ≈ £51.85), with every account in its first 12 months.
    """
    if region == "in":
        return {
            "partner_net": "after GST and payment fees",
            "partner_ex_1": "about ₹49,000 a month",
            "partner_ex_2": "about ₹1.85 lakh a month",
            "partner_ex_3": "about ₹8.9 lakh a month",
            "partner_per_creator": "about ₹990",
            "partner_annual": " On the yearly plan (₹59,999 a year) it is about ₹9,900 in one go, and 10% of each renewal after the first year.",
            "partner_min": "₹2,000",
            "partner_currency": "Indian rupees",
            "partner_where": "Partners in India, the US and the UK.",
            "partner_tax": "We deduct TDS where the law requires it and send you the certificate.",
            "partner_rules_body": "ASCI’s influencer guidelines",
            "partner_label": "“Ad”, “#ad” or “Paid partnership” at the start of the caption or video",
            "partner_video_note": "",
        }
    if region == "uk":
        return {
            "partner_net": "after VAT and payment fees",
            "partner_ex_1": "about £520 a month",
            "partner_ex_2": "about £1,940 a month",
            "partner_ex_3": "about £9,330 a month",
            "partner_per_creator": "about £10",
            "partner_annual": "",
            "partner_min": "£20",
            "partner_currency": "pounds sterling",
            "partner_where": "Partners in the UK, the US and the other countries we sell in.",
            "partner_tax": "We’ll ask for the payment and tax details we need before your first payout.",
            "partner_rules_body": "the CAP Code and CMA guidance",
            "partner_label": "“Ad” up front, before anyone has to click “more”",
            "partner_video_note": " The example dashboard shows rupees; yours shows pounds sterling.",
        }
    return {
        "partner_net": "after sales tax and payment fees",
        "partner_ex_1": "about $650 a month",
        "partner_ex_2": "about $2,440 a month",
        "partner_ex_3": "about $11,700 a month",
        "partner_per_creator": "about $13",
        "partner_annual": "",
        "partner_min": "$25",
        "partner_currency": "US dollars",
        "partner_where": "Partners in the US, the UK and the other countries we sell in.",
        "partner_tax": "We’ll ask for the payment and tax details we need before your first payout.",
        "partner_rules_body": "the FTC Endorsement Guides",
        "partner_label": "“#ad” or “Paid partnership” where people will see it without clicking “more”",
        "partner_video_note": " The example dashboard shows rupees; yours shows US dollars.",
    }


def copy_for(region: str) -> dict[str, str]:
    us = _us()
    if region in ("us", "default"):
        c = dict(us)
    elif region == "uk":
        c = _uk(us)
    elif region == "in":
        c = _in(us)
    else:
        raise KeyError(region)
    c.update(_checklist(region))
    c.update(_partner(region))
    c["market_cards"] = _market_cards(region, c)
    c["creator_price_block"] = india_creator_price_block() if region == "in" else _standard_creator_price(c)
    # Line under each price ("GBP list, confirmed in your proposal"); none where there is nothing to add.
    for key in [k for k in c if k.startswith("price_") and k.endswith("_alt")]:
        c[key] = f'<p class="price-note">{c[key]}</p>' if c[key] else ""
    src = _sources({"in": _SRC_IN, "uk": _SRC_UK}.get(region, _SRC_US))
    c.update(src)
    # Regulator card in "Why it matters": India cites the CCPA source [8]; the UK both ASA [7] and CMA [8]; US the FTC [7].
    c["shift3_refs"] = {"in": src["ref8"], "uk": src["ref7"] + src["ref8"]}.get(region, src["ref7"])
    c["ref_s3"], c["ref_s4"] = (src["ref7"], src["ref8"]) if region == "in" else (src["ref9"], src["ref9"])
    apply_paddle_cta(c, region)
    return c


def regional_path(region: str, path: str) -> str:
    """Map a page path such as '/' or '/pricing' onto a regional URL."""
    prefix = PREFIX[region]
    if path == "/":
        return prefix + "/" if prefix else "/"
    return prefix + path
