# Lead magnet — "2026 Influencer Disclosure Checklist" (IN / US / UK)

Built 21 Nov 2026. **Status: STAGED locally only — nothing deployed, nothing changed on caegis.club or the VPS.**
Nothing has been committed to git either (the working tree also has an unrelated, pre-existing edit to
`deploy/Caddyfile.host` — the access-log block — which was left untouched).

## What was built

1. **Three country checklists** (Markdown source + print-ready A4 PDFs, 2 pages each), written from official sources only:
   - India — ASCI influencer guidelines (2021 + Addendum 1, Addendum 2 on finance/health influencers, Aug 2023),
     ASCI celebrity and VDA guidelines, Department of Consumer Affairs "Endorsements Know-hows!" (Jan 2023, via the
     PIB releases), CCPA misleading-ads guidelines 2022, SEBI reg. 16A (2024), Online Gaming Act 2025 s.6.
   - US — FTC Endorsement Guides 16 CFR 255 (2023), FTC "Disclosures 101", 16 CFR 465 (reviews/testimonials,
     effective 21 Oct 2024), FTC Health Products Compliance Guidance, SEC Marketing Rule 206(4)-1(b).
     No mention of India/Hindi (enforced by `scripts/test_regions.py`).
   - UK — CAP Code sections 2, 3.7, 12, 15, 16, 18; ASA/CAP AdviceOnline + influencers' guide; CMA content-creator
     guidance (Sept 2025), CMA207/CMA208; DMCC Act 2024 Sch. 20 paras 12, 13, 30 (in force 6 Apr 2025); FCA FG24/1.
     No mention of India/Hindi.
   Each has: when to disclose, label wording, placement (captions/"more", stories, video, live, audio), platform
   tools, claims, regulated categories, reviews, records, a 10-point pre-publish quick check with sign-off line,
   a soft "How Caegis helps" paragraph linking to caegis.club/{in,us,uk}, a Sources footer and a "not legal advice" line.
2. **Gated download page** on the static site, rendered per region by `build.py`:
   `/checklist` (x-default, US edition preselected), `/in/checklist`, `/us/checklist`, `/uk/checklist`, plus
   `…/checklist-thanks` (noindex, not in sitemap) as the no-JavaScript fallback.
   - Form: work email (required), name + company (optional), edition (IN/US/UK, preselected by region), consent
     (required), optional updates opt-in, honeypot. Posts to the existing `POST /api/lead` with `interest=checklist`.
   - With JS: the API returns `{"ok":true,"download":"/downloads/…pdf"}` and the page swaps the form for a
     "Download the PDF" button. Without JS: the API 303-redirects to `/{edition}/checklist-thanks` with the link.
   - Same privacy approach as the rest of the site: no cookies, no third-party scripts, no new analytics; the
     optional `caegisTrack` hook only fires if self-hosted analytics is ever enabled.
   - PDFs are served from `/downloads/` (soft gate — the URL works if shared; `robots.txt` now disallows `/downloads/`).
   - Footer "Product" column gets a "Free disclosure checklist" link on every page. CSS/JS cache-buster bumped to `?v=20261121`.
   - Privacy policy (still DRAFT) gained a "Checklist downloads" data item, purpose and retention placeholder.
3. **lead-api changes** (`lead-api/app.py`) — backwards compatible with the demo form:
   - `interest=checklist` (or `source=checklist`) → only email, consent and `edition` (in|us|uk) required; country
     defaults from the edition (IN/US/GB); reply includes the PDF URL; notification email subject
     "[Caegis] Checklist download (XX edition) — …" if SMTP notifications are configured.
   - New `edition` column. **On startup it migrates an existing DB** (`ALTER TABLE leads ADD COLUMN edition`) and
     rewrites an older `leads.csv` with the extra column (all rows kept, atomic replace).
   - Tests: `lead-api/tests/test_app.py` (13 tests: demo unchanged, checklist per edition, validation, honeypot,
     origin check, no-JS redirect, DB+CSV migration). Dev deps in `lead-api/requirements-dev.txt`.

## Files

```
lead-magnet/checklist-IN.md / checklist-US.md / checklist-UK.md   source text (edit these)
lead-magnet/checklist-IN.pdf / checklist-US.pdf / checklist-UK.pdf print-ready PDFs (A4, 2 pages, fonts embedded)
lead-magnet/build_pdfs.py          MD -> HTML -> PDF (Chrome via Playwright) + page-1 PNG + copies into src/static/downloads/
lead-magnet/build/                 intermediate HTML + page-1 previews (checklist-XX-p1.png)
lead-magnet/fonts/                 Inter static TTFs (SIL OFL, LICENSE.txt) used only for the PDFs
src/pages/checklist.html, src/pages/checklist-thanks.html          new pages
src/regions.py                     per-region checklist copy (_checklist)
src/partials/layout.html           footer link + cache-buster
src/static/assets/css/styles.css, src/static/assets/js/main.js     form styles + checklist form handler
src/static/downloads/caegis-influencer-disclosure-checklist-2026-{india,us,uk}.pdf
src/pages/privacy.html             DRAFT privacy text for checklist downloads
build.py                           /checklist meta keys, robots Disallow: /downloads/
lead-api/app.py, lead-api/tests/test_app.py, lead-api/requirements-dev.txt
scripts/test_regions.py            + checklist/PDF/no-India-in-US-UK checks
scripts/check_checklist.py         headless screenshots + JS submit + no-JS fallback
public/                            rebuilt with SITE_URL=https://caegis.club (ready to serve)
screenshots/checklist*.png, screenshots/pdf-checklist-XX-page1.png
```

## Rebuild / test locally

```sh
cd /workspace/caegis-site
.venv-lead/bin/python lead-magnet/build_pdfs.py            # after editing a checklist-XX.md
.venv-lead/bin/python -m pytest lead-api/tests -q
python3 build.py && .venv-lead/bin/python scripts/test_regions.py
CADDY=/workspace/tools/caddy scripts/serve-local.sh &        # http://localhost:8080 (rebuilds public/ for localhost)
.venv-lead/bin/python scripts/check_checklist.py
SITE_URL=https://caegis.club python3 build.py               # ALWAYS rebuild for production afterwards
```
(`/workspace/tools/caddy` is a Caddy v2.10.2 binary downloaded for local preview only.)

## Deploy — only after Srirama approves

Server: srv1351584 (46.28.44.35), site at `/opt/caegis/site`, host-level Caddy, lead API via
`deploy/docker-compose.hostcaddy.yml` on 127.0.0.1:8096 (volume `caegis_leads`). No Caddy config change is needed.

```sh
# 0) (box) final build + tests
cd /workspace/caegis-site && SITE_URL=https://caegis.club python3 build.py \
  && .venv-lead/bin/python scripts/test_regions.py && .venv-lead/bin/python -m pytest lead-api/tests -q

# 1) (server) back up the leads volume first — stop the API so the SQLite WAL is flushed
ssh root@46.28.44.35 'cd /opt/caegis/site/deploy && docker compose -f docker-compose.hostcaddy.yml stop lead-api \
  && mkdir -p /opt/caegis/backups && docker run --rm -v caegis_leads:/d -v /opt/caegis/backups:/b alpine \
     sh -c "cp -a /d/. /b/leads-pre-checklist-$(date +%F)/"'

# 2) (box) copy the code. deploy/ is excluded so the server's live Caddyfile.host/.env are not touched.
rsync -az --exclude .venv-lead --exclude .local-data --exclude screenshots --exclude shots \
  --exclude lead-magnet/build --exclude deploy/ \
  /workspace/caegis-site/ root@46.28.44.35:/opt/caegis/site/

# 3) (server) rebuild static site + restart the lead API (runs the edition-column + CSV migration on start)
ssh root@46.28.44.35 'cd /opt/caegis/site && SITE_URL=https://caegis.club python3 build.py \
  && cd deploy && docker compose -f docker-compose.hostcaddy.yml up -d --build lead-api \
  && docker compose -f docker-compose.hostcaddy.yml logs --tail 20 lead-api'

# 4) verify
curl -s https://caegis.club/api/health                                  # {"ok":true}
curl -s https://caegis.club/uk/checklist | grep -c data-checklist-form  # 1
curl -sI https://caegis.club/downloads/caegis-influencer-disclosure-checklist-2026-us.pdf | head -1   # 200
curl -s https://caegis.club/robots.txt | grep downloads
# then submit https://caegis.club/checklist once in a browser and check the row:
ssh root@46.28.44.35 'cd /opt/caegis/site/deploy && docker compose -f docker-compose.hostcaddy.yml exec lead-api \
  python -c "import sqlite3;print(sqlite3.connect(\"/data/leads.sqlite3\").execute(\"select id,created_at,email,interest,edition from leads order by id desc limit 3\").fetchall())"'
```

Rollback: restore the previous code (`git checkout` / re-rsync the old tree), `SITE_URL=https://caegis.club python3 build.py`,
`docker compose -f docker-compose.hostcaddy.yml up -d --build lead-api`. The added `edition` column is harmless to the old
code; to fully revert data, stop the API and copy `/opt/caegis/backups/leads-pre-checklist-<date>/` back into the volume.

Optional (not done): add `header /downloads/* X-Robots-Tag "noindex"` to the `caegis.club` block in
`deploy/Caddyfile.host` (then `caddy validate --config /etc/caddy/Caddyfile && systemctl reload caddy`), and a
homepage CTA pointing to `/checklist`.

## Uncertain / to review

- **Not legal advice; please have a lawyer skim each edition before promoting it.** Specific points I kept cautious:
  - India: the CCPA "Endorsements Know-hows!" PDF could not be downloaded from consumeraffairs.nic.in (timeout), so CCPA
    points are taken from the official PIB releases (20 Jan 2023, 6 Mar 2023, 10 Jun 2022) and the 2022 guidelines text.
    The Online Gaming Act ad ban is stated as the Act's s.6 prohibition (India Code shows it in force; rules from 1 May 2026).
  - US: ftc.gov returned 404s to automated fetches, so "Disclosures 101" was read from the GPO/govinfo copy (Nov 2019 edition)
    and Parts 255/465 from eCFR. Penalty amounts were deliberately left out (they are inflation-adjusted yearly).
  - UK: the ASA PDF guide was blocked (403) for automated download; content comes from CAP AdviceOnline (updated 2026),
    the CAP Code pages, CMA guidance on GOV.UK and legislation.gov.uk. Whether a paid creator post for a "less healthy"
    food is caught by CAP rule 15.19 is flagged as "check scope" rather than stated.
  - "Good practice" items (repeat label on each story frame; repeat on live streams in the UK) are marked as good practice,
    not as rules.
- The gate is soft: the PDF URLs are public if shared. That's normal for lead magnets; make them signed/expiring later if needed.
- The edition `<select>` on every regional page lists all three markets (so the US/UK pages contain the word "India"
  in that option). The PDFs and US/UK checklist text do not. Remove the India option on /us and /uk if you prefer.
- If SMTP notifications are configured on the server, each checklist download sends one notification email to NOTIFY_TO.
- Privacy policy is still DRAFT; the new retention period is a placeholder.
