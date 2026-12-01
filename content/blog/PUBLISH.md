# Publishing "ASCI influencer guidelines checklist" (blog article 1)

**Status (25 Nov 2026, ~11:00 IST): PUBLISHED live**, originally at https://caegis.club/blog/asci-influencer-guidelines-checklist. **28 Nov 2026:** moved to https://caegis.club/in/blog/asci-influencer-guidelines-checklist (India-only content; since 1 Dec 2026 the Caddy configs 308-redirect only this article's old /blog URL, and /blog while there is no US/UK index, to /in/blog). India checklist PDF updated in the same deploy.

## How staging works

- Source of truth: `content/blog/asci-influencer-guidelines-checklist.md` (`status: draft`).
- `scripts/render_blog.py` turns it into `src/blog/asci-influencer-guidelines-checklist.html` (page fragment + JSON-LD:
  Article, FAQPage, BreadcrumbList). The blog index is hand-written: `src/blog/index.html` (`"draft": true`).
- `build.py` renders `src/blog/*.html` once each (India header/footer copy under /in/blog, en-IN hreflang, India OG image, no region.js; earlier it lived at /blog and Caddy 308-redirects old URLs —
  see deploy/Caddyfile.host). **Drafts are skipped unless `BUILD_DRAFTS=1`**; when staged they are `noindex,nofollow`
  and never added to `sitemap.xml`. So a normal production build (`python3 build.py` on the server) cannot publish them
  by accident.
- Staged output: `public/in/blog/index.html`, `public/in/blog/asci-influencer-guidelines-checklist/index.html`.
- Blog CSS was appended to `src/static/assets/css/styles.css` ("/* Blog */" block, additive only).

## Steps to publish (once Srirama approves)

Run from `/workspace/caegis-site` (or wherever the repo lives).

1. **Final read + dates.** Re-check the sources linked at the bottom of the article for changes since 25 Nov 2026
   (especially the ASCI guidelines PDF and the ASCI code page). In the Markdown front matter set
   `date_published:` and `date_reviewed:` to the publish date; in `src/blog/index.html` update the `datePublished`
   in the JSON-LD and the visible `<time>` date.
2. **Flip to published.**
   ```sh
   sed -i 's/^status: draft/status: published/' content/blog/asci-influencer-guidelines-checklist.md
   sed -i 's/"draft": true/"draft": false/' src/blog/index.html
   .venv-lead/bin/python scripts/render_blog.py      # should print draft=False
   ```
3. **Bump the CSS cache-buster** so returning visitors get the new blog styles (the live CSS is cached for 7 days):
   ```sh
   sed -i 's/styles.css?v=20261121/styles.css?v=YYYYMMDD/' src/partials/layout.html   # use the publish date
   ```
4. **Build and check locally** (production URLs, no BUILD_DRAFTS needed any more):
   ```sh
   SITE_URL=https://caegis.club python3 build.py
   grep -n "blog" public/sitemap.xml          # should match content/blog/sitemap-blog-asci.diff (lastmod = build date)
   grep -n 'name="robots"' public/in/blog/index.html public/in/blog/asci-influencer-guidelines-checklist/index.html   # index,follow
   SITE_ROOT=$PWD/public /workspace/tools/caddy run --config scripts/Caddyfile.local --adapter caddyfile &   # :8080
   .venv-lead/bin/python scripts/check_blog.py http://localhost:8080     # expect "OK: no problems"
   .venv-lead/bin/python scripts/test_regions.py
   ```
   `build.py` writes the sitemap entries itself, so `sitemap-blog-asci.diff` is a reference for what should appear
   (2 new `<url>` entries: `/in/blog/asci-influencer-guidelines-checklist` priority 0.7 and `/in/blog` priority 0.6). Only
   apply it by hand (`patch -p1 < content/blog/sitemap-blog-asci.diff`, then replace `PUBLISH_DATE`) if you ever
   publish without re-running `build.py`.
5. **Optional:** add a "Blog" link to the footer "Product" column in `src/partials/layout.html` (affects every page).
6. **Commit** (`git add build.py scripts/render_blog.py scripts/check_blog.py content/blog src/blog src/static/assets/css/styles.css src/partials/layout.html`
   plus anything else intended). Note the working tree already has other uncommitted changes (lead magnet, lead-api,
   `deploy/Caddyfile.host` access-log block) — review `git status` before committing.
7. **Deploy** per README → "Deploy to production": rsync the repo to `/opt/caegis/site/` (same excludes as the README
   step 1), then on the server `cd /opt/caegis/site && SITE_URL=https://caegis.club python3 build.py`. Caddy serves
   `public/` directly; no reload needed (no Caddyfile change).
8. **Verify live:**
   ```sh
   curl -sI https://caegis.club/in/blog/asci-influencer-guidelines-checklist | head -1     # 200
   curl -sI https://caegis.club/in/blog | head -1                                          # 200
   curl -s https://caegis.club/sitemap.xml | grep -c blog                               # 2
   curl -s https://caegis.club/in/blog/asci-influencer-guidelines-checklist | grep -c 'index,follow'   # 1
   ```
   Then validate the structured data with Google's Rich Results Test and submit the sitemap / request indexing in
   Google Search Console (if set up).

## Rollback

Set `status: draft` / `"draft": true` again, re-run `render_blog.py`, rebuild on the server. The pages disappear from
`public/` and the sitemap on the next build.

## Verification notes (25 Nov 2026)

Copies of the sources used are in `/workspace/research/blog-asci/` (box only).
- Clause numbers come from ASCI's numbered text (2023/08 PDF): 1.1(a)–(d) material connection, 1.2(a)–(g) placement
  (1.2(d) = platform tool in addition to own disclosure), 1.3(a) labels, 1.3(b) language, 1.4 virtual influencers,
  1.5 responsibility, 2 due diligence. The current 2025/04 PDF has the same structure and text (its layout makes the
  numbers hard to read), with the updated Addendum II.
- The ASCI web page (ascionline.in/the-asci-code-guidelines) carries no clause numbers, dates Addendum II 06.03.2025,
  lists "any platform disclosure tool meant for the purpose" instead of naming the Instagram/YouTube tags, and omits the
  "platform tool in addition to own disclosure" line that the PDFs have as 1.2(d). The article cites the PDF for 1.2(d)
  and backs it with the CCPA Know-hows ("separate disclosures shall be made apart from platform disclosure tools").
- Endorsements Know-hows PDF: consumeraffairs.nic.in refused TLS from the box; the text was verified from the Wayback
  Machine copy (snapshot 9 Feb 2025) and the PIB releases of 20 Jan and 6 Mar 2023. The article links the official URL.
- CCPA 2022 guidelines: paragraph numbers not verified, so the article describes the rules and cites the PIB release.

## US and UK articles (from 1 Dec 2026)

An article's market follows its `path`: `/in/blog/<slug>` is India, `/blog/<slug>` is US and UK. For article 2:

1. Put the Markdown in `content/blog/instagram-paid-partnership-label-us-uk.md` with
   `path: /blog/instagram-paid-partnership-label-us-uk` and the usual front matter (`slug`, `status`, `meta_title`,
   `meta_description`, `h1`, `lead`, `author`, `date_published`, `date_reviewed`). Optional: `kicker` (default
   "US & UK · FTC, ASA & CMA"), `breadcrumb`, `about` (`;`-separated).
2. `python scripts/render_blog.py` (needs the `markdown` package). The page links to `/checklist` and `/demo`, uses
   `inLanguage: en`, and must not mention India-only content: `build.py` fails the build if it does.
3. Build. `build.py` writes the page at `/blog/<slug>/` with `hreflang` en-US, en-GB and x-default (all pointing at
   the same URL), adds it and a generated `/blog` index to `sitemap.xml`, and the canonical is the `/blog/` URL.
4. Deploy (README). No Caddy change is needed: Caddy serves `/blog/<slug>` as a file, and once `/blog/index.html`
   exists, `/blog` stops redirecting to the India blog.
5. Verify: `curl -sI https://caegis.club/blog/instagram-paid-partnership-label-us-uk | head -1` → 200, and
   `curl -sI https://caegis.club/blog/asci-influencer-guidelines-checklist | head -3` → 308 to `/in/blog/…`.
