# Daily blog article: playbook for the scheduled agent

A cloud agent runs this once a day (6:00 AM IST). It writes **one** SEO article, checks it, commits it to `main` and
pushes. The VPS publishes it automatically within about 15 minutes (`deploy/blog-autopublish.sh`), but **only if the
push changes nothing outside `content/blog/` and `src/blog/`**. Anything else waits for a manual deploy.

The site sells **Caegis**: a pre-publish check for creators' sponsored videos (YouTube Shorts and long-form videos,
Instagram Reels, TikTok) that flags disclosure, platform-policy and claim problems before posting. Every article exists
to bring organic search traffic from creators, talent managers, agencies and brand teams, and to send readers to the
free checklist and a demo.

## 1. Pick today's topic (news first)

1. **List what is already published**: `ls content/blog/*.md`, and read each file's front matter (`h1`, `path`, `news_url`,
   `date_published`). Never repeat a story (`news_url`) or a headline. Look at the market of the most recent articles.
2. **Search for news from the last 7 days** (WebSearch, several queries, then WebFetch the best results). Look for something
   that happened to a creator, brand or agency over sponsored or promotional content, for example:
   - regulator action: FTC (warning letters, settlements, complaints, rules on reviews and endorsements), UK ASA
     rulings (published every Wednesday) and CMA enforcement, ASCI (complaints reports, influencer advisories),
     India's CCPA / Department of Consumer Affairs notices, SEBI action on finfluencers;
   - lawsuits or legal notices against creators or brands over undisclosed ads, fake reviews or misleading claims;
   - platform bans, strikes, demonetisation or policy changes affecting branded content (YouTube, Instagram, TikTok);
   - a widely reported creator controversy over an undisclosed paid post or a banned product category.
   Good outlets besides the official sites: Reuters, AP, BBC, The Guardian, The Verge, TechCrunch, Business Insider,
   Adweek, Digiday, Marketing Week, Campaign, Social Media Today, The Drum, Economic Times, Mint, The Hindu BusinessLine,
   Medianama, afaqs, exchange4media, LiveLaw, Bar & Bench.
3. **Decide**:
   - A real, verifiable story (at least one reputable report, ideally the regulator's or court's own page) that is new
     to this blog → a **news article** centred on it (`topic_type: news`, `news_url:` its main source). The market
     follows the story: US or UK story → `/blog/<slug>`; India story → `/in/blog/<slug>`; a story elsewhere (EU,
     Australia ...) only if you can draw a clear lesson for US/UK creators → `/blog/`.
   - Nothing qualifies → a **guide** (`topic_type: guide`) for the market that has had fewer articles in the last
     7 days (ties: US/UK). Pick a question people search for that no article here answers yet; ideas below.
4. Never invent or embellish a story. If what you found is a rumour, a single social-media post, or older than 30 days
   and already widely covered, write a guide instead.

Guide ideas (verify every rule against the official page today; skip any already covered):
- US/UK: "#ad vs #sponsored: which disclosure label works in the US and the UK"; "Is Instagram's Paid partnership
  label enough?"; "YouTube's paid promotion setting: what it does and doesn't cover"; "Gifted products: when a free
  product needs a disclosure"; "Affiliate links and discount codes: disclosure rules"; "TikTok branded content:
  products you cannot promote even with #ad"; "TikTok's commercial content toggle explained"; "ASA rules on beauty
  filters"; "Health and supplement claims in creator videos (FTC substantiation)"; "The FTC's rule on fake reviews
  and testimonials"; "Disclosure in livestreams, Stories and podcasts"; "Brand whitelisting and Spark Ads: who
  discloses?"; "A pre-publish checklist for agencies managing 20+ creators"; "What happens after an ASA ruling";
  "Kids and family creators: extra rules"; "Virtual influencers and AI avatars: disclosure".
- India: "ASCI labels that are accepted (and the ones that aren't)"; "Health and finance influencers: ASCI's
  qualification rules"; "SEBI rules for finfluencers"; "CCPA endorsement guidelines and penalties"; "Disclosure in
  Hindi and regional-language videos"; "Gifted products and barter deals in India"; "Real-money gaming and betting
  promotions: what creators must know"; "Celebrity endorsements and due diligence"; "Virtual influencers under ASCI".

## 2. Research

- Read the primary sources yourself (WebFetch): the regulator's ruling or press release, the court filing or the
  report you rely on, and the official rule pages for anything you state about rules. Note each URL and what it says.
- Some official sites block automated clients (ftc.gov often answers bots with 404; tiktok.com may redirect). If you
  cannot read a page, cite a reputable outlet that quotes it, or leave the claim out. Never state a rule you could
  not read today.
- Product claims about Caegis may only use the facts in section 5.

## 3. Write

File: `content/blog/<slug>.md`. Copy the front-matter shape of an existing article. Required:

```
---
slug: <3-10 lowercase words with hyphens, main keyword first>
path: /blog/<slug>            # or /in/blog/<slug> for India
status: published
topic_type: news              # or guide
news_url: <main source URL>   # news only
meta_title: <max 60 chars, main keyword near the start; " — Caegis" is added>
meta_description: <110-160 chars, keyword + what the reader gets>
h1: <the headline, can be longer than meta_title>
lead: <1-2 sentences under the headline>
author: The Caegis team
date_published: <today, YYYY-MM-DD>
date_reviewed: <today>
breadcrumb: <2-4 words>
kicker: <optional, e.g. "UK · ASA ruling" or "US · FTC"; omit for the market default>
---
```

Body, in this order (the renderer depends on the exact headings `## FAQ`, `## Check posts before they go live`,
`## Sources`):

1. A `> ` note first: "Not legal advice. Rules and facts as published on <date>; check the sources before relying on
   them." (one or two lines).
2. An opening of 2-4 short paragraphs: for news, what happened, who, when, according to whom; then why it matters to
   creators and agencies. Put the main keyword in the first 100 words.
3. 3-9 `## ` sections. For news: what happened (facts only, attributed: "the ASA ruled", "according to Reuters"),
   what the rule says (cited), what the creator/brand could have done differently, a short practical checklist
   (a `1. [ ] ...` list becomes a copy-paste checklist). For guides: answer the search question in the first section,
   then the detail, examples (invented names only, e.g. "@mira.glows", "Northlight serum"), mistakes, checklist.
4. `## FAQ`: 3-6 `### Question?` entries with 1-3 sentence answers (they become FAQ rich results).
5. `## Check posts before they go live`: 2-3 sentences on how a pre-publish check would catch this kind of problem,
   using only the product facts in section 5. Calm, no hard sell.
6. `## Sources`: a bullet list of `[Title — Publisher, date](URL)`, official sources first, at least 3.

Length: 1,200-2,000 words before Sources (the checker allows 1,000-2,600). Short paragraphs, plain English,
active voice, UK spelling for UK stories and US spelling otherwise (India: UK spelling). Tables are fine.
Link at least two site pages in the body: US/UK `/checklist`, `/pricing`, `/demo`, `/blog/<other-article>`;
India `/in/checklist`, `/in/pricing`, `/in/demo`, `/in/blog/<other-article>`.

## 4. Rules that are never broken

- **Truth.** Every fact about a real case links to its source. Attribute allegations ("the complaint alleges", "the
  ASA said"); never state guilt that a regulator or court has not found; no speculation about motives. Name real
  people, creators and companies only as the source names them; do not add details about private individuals.
  Quote at most one short passage (under 15 words) per source, in quotation marks; otherwise paraphrase.
- **No over-claims** about anyone, including Caegis: never "compliant", "guaranteed", "100%", "never banned",
  "approved by", "legal approval", "Ready to post". Caegis "flags", "checks", "cites the rule"; it does not decide
  what the law requires, and it is not legal advice.
- **Regions.** US/UK articles (`/blog/`) never mention India, Indian languages, ASCI, CCPA, SEBI, ₹/INR, lakh/crore or
  link to `/in/` (the build fails). India articles (`/in/blog/`) never mention TikTok (blocked in India since 2020).
- **Invented names only** in examples. No platform logos or images; the article is text only.
- Do not edit anything outside `content/blog/<slug>.md` and `src/blog/<slug>.html` (no layout, CSS, other articles,
  scripts). If something else seems broken, say so in your final report instead.

## 5. Product facts you may use (true as of 2 Dec 2026)

Caegis checks a video before it is posted: YouTube Shorts and long-form YouTube videos (up to 30 minutes), Instagram
Reels and TikTok, for audiences in the US, the UK and India. It reads speech, captions and on-screen text and flags
disclosure, platform-policy and claim problems against 90 policy rules taken from official pages (FTC, ASA/CAP, CMA,
platform policies; India: ASCI, Department of Consumer Affairs, CCPA, SEBI). Each finding links the rule it relies on
and pins evidence to the second in the video; findings it cannot back with evidence are dropped. It suggests a
corrected caption, has an instant caption check, checks a sponsor's brief (must-say lines, banned words, required
hashtags and mentions), spots the same footage reused across clients, keeps a rights ledger and builds a shareable
evidence pack. The verdict reads "Fix before posting", "Review before posting" or "No issues found by these checks".
Plans: an Individual Creator plan (up to 100 video reviews a month) and agency plans; free disclosure checklist at
`/checklist` (`/in/checklist`). Never mention prices in articles.

## 6. Check, build, commit, push

```sh
pip install -q markdown                                   # once
python scripts/check_article.py content/blog/<slug>.md    # fix every problem it lists, then re-run
python scripts/render_blog.py                             # writes src/blog/<slug>.html
SITE_URL=https://caegis.club python build.py              # must end with "built N pages"
python scripts/test_regions.py && python scripts/check_links.py
git status --short                                        # only the two new files
git add content/blog/<slug>.md src/blog/<slug>.html
git -c user.name=sriramakh -c user.email=23517120+sriramakh@users.noreply.github.com \
  commit -m "Blog: <headline>" -m "<news|guide>, <market>. Source: <news_url or main rule page>"
git push origin HEAD:main
```

`render_blog.py` re-renders every article; if `git status` shows other `src/blog/*.html` files changed, restore them
(`git checkout -- <file>`) and commit only your two files. Never commit `public/`. Never force-push. If `git push` is
rejected because `main` moved, `git pull --rebase origin main` and push again. If pushing to `main` is not allowed,
push to `claude/blog-<date>` and say so.

Finish with a short report: the headline, URL (`https://caegis.club<path>`), news or guide, the main sources, and
anything you were unsure about.
