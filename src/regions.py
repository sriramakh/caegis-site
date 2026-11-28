"""Regional marketing copy for the Caegis site.

Regions:
  in — India (ASCI, Hindi + English, INR)
  us — United States (FTC Endorsement Guides, English, USD)
  uk — United Kingdom (ASA/CAP Code + CMA guidance, UK English, GBP)
  default — same copy as US (x-default / rest of world), unprefixed URLs

Pricing (documented for the parent report):
  India keeps the existing INR agency list, with the same approximate USD references,
  plus an Individual Creator launch price of ₹5,999/month (₹11,999 struck through).
  US list is the GTM plan international rate of ~1.5× the published USD
  approximations, then rounded: pilot $0–250, Starter $450, Pro $1,050,
  Enterprise from $2,700 per month. The creator launch price uses a clean
  USD point below Starter, at the same ~50% strike-through as India:
  $129 struck through to $69/month (not the 1.5× agency markup).
  UK is that USD list converted at £1 = $1.25 and rounded: pilot £0–200,
  Starter £350, Pro £850, Enterprise from £2,200 per month. Creator is
  £99 struck through to £55/month. All creator plans include up to 30
  video reviews a month; extras are agreed in the proposal, as with other tiers.
"""

from __future__ import annotations

REGIONS = ("default", "in", "us", "uk")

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


def _us() -> dict[str, str]:
    return {
        # Home meta
        "meta_title_home": "Caegis — pre-publish compliance for creator agencies",
        "meta_desc_home": "Caegis checks YouTube and Instagram videos before they go live: policy risks, missing #ad disclosures, reused footage across clients. Disclosure wording is checked against FTC guidance, with timestamped findings and fixes.",
        # Pricing / demo meta
        "meta_title_pricing": "Pricing — Caegis plans for individual creators and agencies",
        "meta_desc_pricing": "An individual creator plan at a launch price, plus a 30-day design-partner pilot and agency plans. Prices in USD. Book a demo to get a proposal.",
        "meta_title_demo": "Book a demo or pilot — Caegis",
        "meta_desc_demo": "Tell us about your agency or channel and we’ll set up a demo or a 30-day pilot of Caegis, pre-publish compliance for YouTube and Instagram.",
        # Layout
        "footer_blurb": "Pre-publish compliance for creators and creator agencies on YouTube and Instagram.",
        "footer_fine": "Caegis gives automated, heuristic guidance. It is not legal advice and cannot guarantee that a platform will not remove, restrict, demonetize or strike content.",
        "footer_built_for": "For US agencies",
        "footer_affiliate": "YouTube and Instagram are trademarks of their respective owners. Caegis is not affiliated with or endorsed by Google, YouTube, Meta, Instagram or the FTC.",
        # Footer: the blog is India-only content, so it is linked only from /in/ pages.
        "footer_blog_li": "",
        "geo_attribution": "Approximate country detection on this site uses IP geolocation data created by DB-IP, available from <a href=\"https://db-ip.com/\" rel=\"noopener\" target=\"_blank\">db-ip.com</a>, licensed under <a href=\"https://creativecommons.org/licenses/by/4.0/\" rel=\"noopener\" target=\"_blank\">CC BY 4.0</a>.",
        # Hero
        "hero_lead": "Caegis reviews YouTube and Instagram videos before they go live — for agencies managing many creators and for creators publishing their own. Every finding comes with its evidence (timestamped when it is in the video), the official rule it relates to and a suggested fix.",
        "hero_point_disclosure": "Disclosure wording checked against FTC guidance, cited to the FTC’s own pages",
        "report_cite": "Cited to YouTube, Instagram &amp; FTC official pages",
        # Stats 3 and 4 (1–2 are global)
        "stat3_v": "Clear &amp; conspicuous",
        "stat3_p": "The FTC Endorsement Guides require a clear, conspicuous disclosure whenever a creator has a material connection to a brand.",
        "stat3_href": "https://www.ftc.gov/business-guidance/resources/ftcs-endorsement-guides-what-people-are-asking",
        "stat3_src": "Source: FTC Endorsement Guides",
        "stat4_v": "Brand safety",
        "stat4_p": "A missing #ad label, a policy strike or reused footage can put a brand campaign — and every creator on it — at risk before anyone on the team sees the post.",
        "stat4_href": "https://support.google.com/youtube/answer/154670",
        "stat4_src": "Source: YouTube paid promotion policy",
        # Problem
        "problem_enforcement": "Platform systems match pixels and audio. They don’t read your license email, your intent or your fair-use argument.",
        "problem_regulators": "In the US, the FTC can take action against advertisers, agencies and endorsers for deceptive endorsements, including a hidden or easy-to-miss #ad disclosure.",
        # How it works
        "how_read": "Speech is transcribed, key frames are sampled scene by scene, and on-screen text, handles, watermarks and logos are read.",
        "how_rules": "Deterministic checks plus an AI review that can only cite a versioned rule library written from official YouTube, Instagram and Meta pages, plus a US pack of FTC guidance (Disclosures 101, the Endorsement Guides and their FAQ, the rule on fake reviews and testimonials, health-claims and earnings guidance, and advertising to children) that applies when the US is one of the review’s audience markets. Community-guidelines risk flags are raised from speech, on-screen text, captions and hashtags. Uncited findings are discarded.",
        # Features
        "feat_disclosure": "Finds missing or buried “Ad”, “Sponsored” and “Paid partnership” labels, sponsors named on screen or in speech, and labels that aren’t at the start of the caption. Wording is judged for each audience market you choose — under FTC guidance “#sp” or a bare “collab” isn’t clear — and you get a suggested corrected caption, cited to the FTC’s pages.",
        "feat_ledger_title": "Rights &amp; license ledger",
        "feat_ledger_body": "Record licenses, permissions and brand agreements with proof files. Findings reference the ledger, so a licensed clip or a disclosed deal shows up as covered.",
        "feat_lang_title": "Brand-safety reviews",
        "feat_lang_body": "Flags policy, disclosure and reuse issues that can put a brand campaign at risk, so account teams can fix them before the post goes live.",
        # Built-for
        "built_kicker": "For US agencies",
        "built_title": "Creator compliance starts with a clear #ad, brand-safety and the FTC Endorsement Guides.",
        "built_body": "US agencies ship sponsored YouTube and Instagram content under the FTC Endorsement Guides and platform paid-promotion rules. A missing or buried disclosure, or the same clip used for two clients, is a brand-safety problem as well as a policy one. Caegis checks the video before it is published and cites the rule it relates to.",
        "built_li1": "Disclosure checks for #ad, Paid partnership and buried or missing labels",
        "built_li2": "A US pack of 9 FTC rules: Disclosures 101, the Endorsement Guides and FAQ, the fake-reviews rule, health-claims and earnings guidance, and advertising to children",
        "built_li3": "Brand-safety and platform-policy risk on YouTube and Instagram",
        "built_li4": "Repost matching across clients, a rights ledger and appeal evidence packs",
        "market_in_p": "Platform-policy checks plus India’s ad-disclosure guidance, for agencies and creators in India.",
        "market_in_badge": "Available",
        "market_in_class": "badge badge-ok",
        "market_us_p": "YouTube &amp; Instagram policy checks, #ad wording checked against FTC guidance, brand-safety, repost matching, rights ledger and evidence packs.",
        "market_us_badge": "Available",
        "market_us_class": "badge badge-ok",
        "market_uk_p": "YouTube &amp; Instagram policy checks, ad labels checked against ASA, CAP and CMA guidance, repost matching, rights ledger and evidence packs.",
        "market_uk_badge": "Available",
        "market_uk_class": "badge badge-ok",
        # Compare
        "compare_speech": "Transcribed in English, each issue timestamped",
        "compare_disclosure": "Checked against FTC guidance and platform rules for the audience markets you choose, cited",
        "compare_licences_th": "Licenses &amp; permissions",
        # Scenarios
        "scn_buried": "The FTC Endorsement Guides say disclosures must be clear and conspicuous — a #ad buried in a hashtag stack is easy to miss.",
        "scn_licence_fix": "Flagged as third-party broadcast footage. Record the license in the ledger, or cut the segment.",
        # FAQ
        "faq_youtube": "No — use both. YouTube’s checks look for Content ID matches and ad suitability after you upload, on YouTube only. Caegis runs before upload, covers Instagram as well as YouTube, and also checks community guidelines, sponsorship disclosure, claims and your own licenses.",
        "faq_citations": "From a versioned library of 63 rules, each written from an official page that was read and dated: YouTube, Instagram and Meta policies, plus advertising-regulator packs for the US (FTC), the UK (ASA, CAP and CMA) and India that apply to the audience markets you choose for a review. The AI can only cite rules in that library; anything it can’t tie to a rule is thrown away.",
        "faq_extra": """          <details>
            <summary>Do you check FTC Endorsement Guides and #ad disclosures?</summary>
            <p>Yes. When the US is one of a review’s audience markets, disclosure wording is checked against the FTC guidance in the US pack — Disclosures 101, the Endorsement Guides and their FAQ, and the rule on fake reviews and testimonials — and each finding cites the FTC’s page. You choose the markets; Caegis doesn’t decide which country’s rules apply to you, can’t see whether a platform’s paid-partnership setting is switched on, and isn’t legal advice.</p>
          </details>""",
        "cta_band_p": "We work with agencies and individual creators in the US, India and the UK.",
        # Pricing
        "pricing_lead": "Individual creators can start on a monthly launch price. Agencies typically begin with a 30-day pilot on a dedicated instance. Plans are confirmed in a written proposal — there’s no self-serve checkout yet.",
        "price_cg_li": "YouTube Community Guidelines and Instagram/Meta Community Standards risk flags",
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
        "demo_country_us_sel": " selected",
        "demo_country_gb_sel": "",
        "thanks_lead": "We’ll reply within two business days. If it’s urgent, email <a href=\"mailto:hello@caegis.club\">hello@caegis.club</a>.",
        "thanks_home": "Back to home",
    }


def _uk(base: dict[str, str]) -> dict[str, str]:
    c = dict(base)
    c.update({
        "meta_title_home": "Caegis — pre-publish compliance for creator agencies",
        "meta_desc_home": "Caegis checks YouTube and Instagram videos before they go live: policy risks, missing ad disclosures, reused footage across clients. Ad labels are checked against ASA, CAP and CMA guidance, with timestamped findings and fixes.",
        "meta_title_pricing": "Pricing — Caegis pilot programme and agency plans",
        "meta_desc_pricing": "Start with a 30-day design-partner pilot, then move to an agency plan. Prices in GBP. Book a pilot to get a proposal.",
        "footer_built_for": "For UK agencies",
        "footer_fine": "Caegis gives automated, heuristic guidance. It is not legal advice and cannot guarantee that a platform will not remove, restrict, demonetise or strike content.",
        "footer_affiliate": "YouTube and Instagram are trademarks of their respective owners. Caegis is not affiliated with or endorsed by Google, YouTube, Meta, Instagram, the ASA or the CMA.",
        "hero_point_disclosure": "Ad-label wording checked against ASA, CAP and CMA guidance, cited to their own pages",
        "report_cite": "Cited to YouTube, Instagram &amp; ASA official pages",
        "stat3_v": "Obviously identifiable",
        "stat3_p": "The ASA/CAP Code requires advertising, including influencer posts, to be obviously identifiable as advertising.",
        "stat3_href": "https://www.asa.org.uk/advice-online/recognising-ads-social-media.html",
        "stat3_src": "Source: ASA, recognising ads in social media",
        "stat4_v": "CMA guidance",
        "stat4_p": "The CMA can take enforcement action where advertising is not obviously identifiable as advertising, including hidden endorsements.",
        "stat4_href": "https://www.gov.uk/government/publications/social-media-endorsements-guide-for-influencers-and-brands",
        "stat4_src": "Source: CMA, social media endorsements guidance",
        "problem_enforcement": "Platform systems match pixels and audio. They don’t read your licence email, your intent or your fair-dealing argument.",
        "problem_regulators": "In the UK, the ASA can rule against hidden advertising under the CAP Code, and the CMA can take enforcement action where an ad is not obviously identifiable.",
        "how_rules": "Deterministic checks plus an AI review that can only cite a versioned rule library written from official YouTube, Instagram and Meta pages, plus a UK pack (ASA guidance on recognising ads, the ASA/CAP/CMA influencers’ guide, CAP Code section 2, CMA guidance for content creators, affiliate links, filters and before-and-after images, and age-restricted ads) that applies when the UK is one of the review’s audience markets. Community-guidelines risk flags are raised from speech, on-screen text, captions and hashtags. Uncited findings are discarded.",
        "feat_disclosure": "Finds missing or buried “Ad” and “Advertisement” labels, sponsors named on screen or in speech, and labels that aren’t at the start of the caption. Wording is judged for each audience market you choose — under ASA and CMA guidance “Sponsored”, “#gifted” or “#collab” on their own aren’t clear — and you get a suggested corrected caption, cited to the ASA, CAP or CMA page.",
        "feat_ledger_title": "Rights &amp; licence ledger",
        "feat_ledger_body": "Record licences, permissions and brand agreements with proof files. Findings reference the ledger, so a licensed clip or a disclosed deal shows up as covered.",
        "feat_lang_body": "Flags policy, disclosure and reuse issues that can put a brand campaign at risk, so account teams can fix them before the post goes live.",
        "built_kicker": "For UK agencies",
        "built_title": "Creator compliance in the UK starts with the ASA/CAP Code and CMA guidance.",
        "built_body": "UK agencies publish sponsored YouTube and Instagram content under the ASA/CAP Code and CMA guidance: advertising must be obviously identifiable as advertising. A missing or buried ad label, or the same clip used for two clients, is a problem for the brand as well as the creator. Caegis checks the video before it is published and cites the rule it relates to.",
        "built_li1": "Disclosure checks for Ad, Advertisement, Gifted and buried or missing labels",
        "built_li2": "A UK pack of 8 rules from the ASA, CAP and CMA: recognising ads, the influencers’ guide, CAP Code section 2, affiliate links, filters and age-restricted ads",
        "built_li3": "Platform-policy risk on YouTube and Instagram",
        "built_li4": "Repost matching across clients, a rights ledger and appeal evidence packs",
        "market_us_p": "YouTube &amp; Instagram policy checks, #ad wording checked against FTC guidance, repost matching, rights ledger and evidence packs.",
        "market_us_badge": "Available",
        "market_us_class": "badge badge-ok",
        "market_uk_p": "YouTube &amp; Instagram policy checks, ad labels checked against ASA, CAP and CMA guidance, repost matching, rights ledger and evidence packs.",
        "market_uk_badge": "Available",
        "market_uk_class": "badge badge-ok",
        "compare_disclosure": "Checked against ASA, CAP and CMA guidance and platform rules for the audience markets you choose, cited",
        "compare_licences_th": "Licences &amp; permissions",
        "scn_buried": "The CAP Code requires advertising to be obviously identifiable — a disclosure buried among hashtags may not count.",
        "scn_licence_fix": "Flagged as third-party broadcast footage. Record the licence in the ledger, or cut the segment.",
        "faq_youtube": "No — use both. YouTube’s checks look for Content ID matches and ad suitability after you upload, on YouTube only. Caegis runs before upload, covers Instagram as well as YouTube, and also checks community guidelines, sponsorship disclosure, claims and your own licences.",
        "faq_citations": "From a versioned library of 63 rules, each written from an official page that was read and dated: YouTube, Instagram and Meta policies, plus advertising-regulator packs for the US (FTC), the UK (ASA, CAP and CMA) and India that apply to the audience markets you choose for a review. The AI can only cite rules in that library; anything it can’t tie to a rule is thrown away.",
        "faq_extra": """          <details>
            <summary>Do you check the ASA/CAP Code and CMA guidance?</summary>
            <p>Yes. When the UK is one of a review’s audience markets, ad labels are checked against the UK pack — ASA guidance on recognising ads, the ASA/CAP/CMA influencers’ guide, CAP Code section 2 and CMA guidance for content creators — and each finding cites the official page. You choose the markets; Caegis doesn’t decide which country’s rules apply to you, can’t see whether a platform’s paid-partnership setting is switched on, and isn’t legal advice.</p>
          </details>""",
        "cta_band_p": "We work with agencies and individual creators in the UK, India and the US.",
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
        "meta_desc_home": "Caegis checks YouTube and Instagram videos before they go live: policy risks, missing ad disclosures, reused footage across clients. Hindi + English, with disclosure checked against ASCI and Department of Consumer Affairs guidance, and timestamped findings and fixes.",
        "meta_title_pricing": "Pricing — Caegis plans for individual creators and agencies",
        "meta_desc_pricing": "An individual creator plan at a launch price of ₹5,999 a month, plus a 30-day design-partner pilot and agency plans. Prices in INR with approximate USD equivalents. Book a demo to get a proposal.",
        "footer_blurb": "Pre-publish compliance for creators and creator agencies. Built in India for YouTube and Instagram.",
        "footer_fine": "Caegis gives automated, heuristic guidance. It is not legal advice and cannot guarantee that a platform will not remove, restrict, demonetise or strike content.",
        "footer_built_for": "India-first",
        "footer_affiliate": "YouTube and Instagram are trademarks of their respective owners. Caegis is not affiliated with or endorsed by Google, YouTube, Meta, Instagram or ASCI.",
        "hero_lead": "Caegis reviews YouTube and Instagram videos before they go live, in Hindi and English — for agencies managing many creators and for creators publishing their own. Every finding comes with its evidence (timestamped when it is in the video), the official rule it relates to and a suggested fix.",
        "hero_point_disclosure": "Disclosure checks against ASCI’s influencer guidelines and the Department of Consumer Affairs know-hows",
        "report_cite": "Cited to YouTube, Instagram &amp; ASCI official pages",
        "stat3_v": "98%",
        "stat3_p": "of the 1,015 influencer ads ASCI investigated in 2024-25 had to be modified.",
        "stat3_href": "https://www.afaqs.com/news/advertising/offshore-betting-and-realty-emerge-as-the-most-violative-sectors-asci-9314896",
        "stat3_src": "Source: afaqs, ASCI Annual Complaints Report",
        "stat4_v": "₹50 lakh",
        "stat4_p": "maximum CCPA penalty for repeat misleading endorsements in India, plus a possible endorsement ban.",
        "stat4_href": "https://www.digit.in/news/general/influencers-may-be-liable-to-pay-50-lakhs-for-not-disclosing-sponsorships-66917.html",
        "stat4_src": "Source: Digit, CCPA guidelines",
        "problem_enforcement": "Platform systems match pixels and audio. They don’t read your licence email, your intent or your fair-use argument.",
        "problem_regulators": "In India, undisclosed or misleading endorsements can draw ASCI complaints and CCPA penalties — for the creator, not just the brand.",
        "how_read": "Speech is transcribed in Hindi and English, key frames are sampled scene by scene, and on-screen text, handles, watermarks and logos are read.",
        "how_rules": "Deterministic checks plus an AI review that can only cite a versioned library of 63 rules written from official pages: YouTube, Instagram and Meta policies plus an India pack (ASCI’s influencer and health &amp; wellness guidelines, the Department of Consumer Affairs “Endorsements Know-hows”, the CCPA’s 2022 misleading-ads guidelines and SEBI’s finfluencer circular), with US (FTC) and UK (ASA, CAP, CMA) packs when you also review for those audiences. Community-guidelines risk flags are raised from speech, on-screen text, captions and hashtags. Uncited findings are discarded.",
        "feat_disclosure": "Finds missing or buried “Ad”, “Sponsored”, “Collab” and Hindi labels, sponsors named on screen or in speech, and labels that aren’t at the start of the caption — judged against ASCI’s influencer guidelines and the Department of Consumer Affairs know-hows, with a suggested corrected caption.",
        "feat_ledger_title": "Rights &amp; licence ledger",
        "feat_ledger_body": "Record licences, permissions and brand agreements with proof files. Findings reference the ledger, so a licensed clip or a disclosed deal shows up as covered.",
        "feat_lang_title": "Hindi + English",
        "feat_lang_body": "Speech, captions and on-screen text in Hindi and English, with evidence quoted in Devanagari where it appears that way.",
        "built_kicker": "India-first",
        "built_title": "Influencer-compliance tools are mostly built around US rules. Caegis starts with India.",
        "built_body": "Indian agencies publish in Hindi, Hinglish and English, under ASCI’s influencer guidelines and the CCPA’s endorsement rules. A tool built only for English and US rules won’t look for a “विज्ञापन” label on screen or a sponsor named in Hindi speech. Caegis reads both languages and cites the Indian guidance alongside platform policy.",
        "built_li1": "Hindi speech recognition and Hindi on-screen text reading",
        "built_li2": "An India pack of 5 rules: ASCI’s influencer and health guidelines, the Department of Consumer Affairs know-hows, the CCPA’s misleading-ads guidelines and SEBI’s finfluencer circular",
        "built_li3": "Claims checks that matter in India — e.g. “guaranteed returns” in finance content, cure claims in health and beauty",
        "built_li4": "Broadcaster, studio and label logos and names flagged as third-party rights signals",
        "market_in_p": "Platform policy + ASCI and Department of Consumer Affairs disclosure guidance, Hindi and English.",
        "footer_blog_li": '<li><a href="/in/blog">Blog</a></li>',
        "market_in_badge": "Available",
        "market_in_class": "badge badge-ok",
        "market_us_p": "YouTube &amp; Instagram policy checks, #ad wording checked against FTC guidance, repost matching, rights ledger and evidence packs.",
        "market_us_badge": "Available",
        "market_us_class": "badge badge-ok",
        "market_uk_p": "Platform policy checks, ad labels checked against ASA, CAP and CMA guidance, repost matching, rights ledger and evidence packs.",
        "market_uk_badge": "Available",
        "market_uk_class": "badge badge-ok",
        "compare_speech": "Transcribed in Hindi &amp; English, each issue timestamped",
        "compare_disclosure": "Checked against ASCI and platform rules, cited",
        "compare_licences_th": "Licences &amp; permissions",
        "scn_buried": "ASCI says disclosure buried among hashtags doesn’t count.",
        "scn_licence_fix": "Flagged as third-party broadcast footage. Record the licence in the ledger, or cut the segment.",
        "faq_youtube": "No — use both. YouTube’s checks look for Content ID matches and ad suitability after you upload, on YouTube only. Caegis runs before upload, covers Instagram as well as YouTube, and also checks community guidelines, sponsorship disclosure, claims and your own licences.",
        "faq_citations": "From a versioned library of 63 rules, each written from an official page that was read and dated: YouTube, Instagram and Meta policies, plus advertising-regulator packs for India (ASCI, the Department of Consumer Affairs, the CCPA and SEBI), the US (FTC) and the UK (ASA, CAP and CMA) that apply to the audience markets you choose for a review. The AI can only cite rules in that library; anything it can’t tie to a rule is thrown away.",
        "faq_extra": """          <details>
            <summary>Do you support Hindi?</summary>
            <p>Yes. Speech, captions and on-screen text in Hindi and English, with evidence quoted in the original script.</p>
          </details>
          <details>
            <summary>We also post for US or UK audiences. Does it check their rules?</summary>
            <p>Yes. Choose the US or the UK as one of a review’s audience markets and disclosure wording is also checked against the FTC pack (US) or the ASA, CAP and CMA pack (UK), and cited to those regulators’ pages — alongside platform-policy and community-guidelines checks, repost matching, the rights ledger and evidence packs. You choose the markets; Caegis doesn’t decide which country’s rules apply to you.</p>
          </details>""",
        "cta_band_p": "We work with agencies and individual creators in India, the US and the UK.",
        "price_creator_was": "₹11,999",
        "price_creator_amt": "₹5,999",
        "price_creator_per": "/ month",
        "price_creator_alt": "Launch price · ≈ US$72 / month (approx.)",
        "price_creator_li3": "Policy and ad-disclosure checks, Hindi + English",
        "price_pilot_amt": "₹0–15,000",
        "price_pilot_alt": "≈ US$0–180 (approx.)",
        "price_starter_amt": "₹25,000",
        "price_starter_alt": "≈ US$300 / month (approx.)",
        "price_starter_li3": "Policy &amp; ad-disclosure checks, Hindi + English",
        "price_pro_amt": "₹60,000",
        "price_pro_alt": "≈ US$700 / month (approx.)",
        "price_ent_per": "from ₹1.5 lakh / month",
        "price_ent_alt": "≈ from US$1,800 / month (approx.), annual",
        "pricing_notes": "<strong>Notes.</strong> INR prices exclude GST. USD figures are approximate conversions for reference only; US and UK agencies receive a USD or GBP quote in their proposal. Review volumes are indicative and agreed per proposal. Optional paid lookups (music identification, web image search) are off by default and discussed separately. Pricing may change while we’re in the pilot phase.",
        "pricing_faq_rules_q": "Do you support US and UK rules?",
        "pricing_faq_rules_a": "Yes, as market packs: choose the US or the UK as one of a review’s audience markets and disclosure wording is also checked against FTC guidance (US) or ASA, CAP and CMA guidance (UK) and cited to those regulators’ pages, alongside platform-policy and community-guidelines checks, repost matching, the rights ledger and evidence packs.",
        "demo_lead": "Share a few details and we’ll reply within two working days to set up a 30-minute walkthrough or a 30-day pilot.",
        "demo_placeholder": "e.g. sponsored Reels for 20 beauty creators, Hindi + English",
        "demo_country_us_sel": "",
        "demo_country_in_sel": " selected",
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
    return c


def regional_path(region: str, path: str) -> str:
    """Map a page path such as '/' or '/pricing' onto a regional URL."""
    prefix = PREFIX[region]
    if path == "/":
        return prefix + "/" if prefix else "/"
    return prefix + path
