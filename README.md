# caegis.club

Marketing site for **Caegis**, pre-publish compliance for creator agencies on YouTube, Instagram and TikTok (the product app is CreatorShield). Pages are built per region — `/` (US-style x-default), `/in/`, `/us/` and `/uk/` — from `src/` with `build.py`. India articles live under `/in/blog/`, US and UK articles under `/blog/` (the market follows the article's `path`; see `scripts/render_blog.py`). A small lead-capture API lives in `lead-api/`.

This repository is the site source only. It does not include production secrets, lead data, volume dumps, or the built `public/` output. Copy `deploy/.env.example` to `deploy/.env` (mode 600) on the server; never commit `.env`.

## Deploy to production

The live site is https://caegis.club on a VPS whose **host-level systemd Caddy** also serves other sites. That Caddy serves `/opt/caegis/site/public` and imports the Caegis site block from `/etc/caddy/caegis.caddy` (installed from `deploy/Caddyfile.host`). The lead API runs from `deploy/docker-compose.hostcaddy.yml` on `127.0.0.1:8096`, with data in the `caegis_leads` volume. First-time setup (DNS, the Caddy import, `/etc/caddy/caegis.env`, secrets) is in `DEPLOY.md`.

In the commands below `DEPLOY_HOST` is your SSH target, e.g. `export DEPLOY_HOST=root@<vps-ip>` (keep the key in `~/.ssh/config`). Always use `-f docker-compose.hostcaddy.yml` on the server — the default `docker-compose.yml` is the standalone variant and would break production. Do not change the outreach sender, its gates, or the CreatorShield stack as part of a site update.

1. Back up the `caegis_leads` volume:

   ```sh
   ssh "$DEPLOY_HOST" 'DEST=/opt/caegis/backups/leads-$(date +%F) && mkdir -p "$DEST" \
     && docker run --rm -v caegis_leads:/d -v "$DEST":/b alpine sh -c "cp -a /d/. /b/"'
   ```

2. Rsync this project to `/opt/caegis/site/`. `--delete` removes files you deleted locally; the excludes protect what only exists on the server (`deploy/.env`, the built `public/`) and local-only clutter. Dry-run first:

   ```sh
   rsync -az --delete --itemize-changes --dry-run \
     --exclude /.git/ --exclude /deploy/.env --exclude /public/ --exclude '/.public-build-*' \
     --exclude '/.venv*/' --exclude /.local-data/ --exclude /screenshots/ --exclude /shots/ \
     --exclude /lead-magnet/build/ --exclude __pycache__/ --exclude .pytest_cache/ \
     ./ "$DEPLOY_HOST:/opt/caegis/site/"
   # looks right? run the same command without --dry-run
   ```

3. Build the static site on the server. `build.py` renders into a temporary directory and swaps it into `public/` atomically, so the live site never serves a half-built tree:

   ```sh
   ssh "$DEPLOY_HOST" 'cd /opt/caegis/site && set -a && . /opt/caegis/secrets/site-analytics.env && set +a && SITE_URL=https://caegis.club python3 build.py'
   ```

4. If `deploy/Caddyfile.host` changed, install it. The script validates the full Caddy config with the new file before touching the live one, then reloads Caddy:

   ```sh
   ssh "$DEPLOY_HOST" bash /opt/caegis/site/deploy/install-caddy-site.sh
   ```

5. Rebuild and restart the lead API:

   ```sh
   ssh "$DEPLOY_HOST" 'cd /opt/caegis/site/deploy && docker compose -f docker-compose.hostcaddy.yml up -d --build lead-api \
     && docker compose -f docker-compose.hostcaddy.yml logs --tail 20 lead-api'
   ```

Then run the checks in `DEPLOY.md` → "Verify".

## Daily blog articles

A cloud scheduled task (claude.ai/code/routines, "Caegis daily blog article", 6:00 AM IST) writes one article a day
by following `content/blog/DAILY.md`: news about bans, legal notices, lawsuits or regulator rulings when there is a
verifiable story, otherwise an evergreen guide. It checks the article (`scripts/check_article.py`), renders it,
builds, runs the tests and pushes to `main`. On the VPS, `caegis-blog-publish.timer` runs `deploy/blog-autopublish.sh`
every 15 minutes: it publishes a new `main` only if every change since `DEPLOYED_COMMIT` is under `content/blog/` or
`src/blog/` and the build and tests pass in `/opt/caegis/staging-site`; anything else waits for a manual deploy
(after which it resumes). Install or update the timer with `bash /opt/caegis/site/deploy/install-blog-autopublish.sh`;
pause it with `systemctl disable --now caegis-blog-publish.timer`; logs: `journalctl -u caegis-blog-publish`.
To take an article down, delete its two files (`content/blog/<slug>.md`, `src/blog/<slug>.html`) and push.
Manual deploys must copy the whole tree (README step 2, not just the files a commit changed), keep `DEPLOYED_COMMIT` (`git log -1 --format="%H %s"`) and must not delete the server-only
`src/static/assets/img/outreach/` images.

## Local preview and tests

```sh
python3 build.py                     # works on Windows too
python3 -m venv .venv-lead && .venv-lead/bin/pip install -r lead-api/requirements-dev.txt
.venv-lead/bin/python -m pytest lead-api/tests -q
python3 scripts/test_regions.py      # regional copy, India-only content, OG images
python3 scripts/check_links.py       # internal links, canonicals, sitemap
CADDY=/path/to/caddy scripts/serve-local.sh   # http://localhost:8080
```

CI (`.github/workflows/ci.yml`) runs the API tests, a build, `test_regions.py` and `check_links.py` on every push and pull request. Share images are rendered from `scripts/og.html` with `scripts/render_og.py` (needs Playwright and a local Chrome).

## Content rules

Only claim features the CreatorShield app has. Hindi, ASCI and INR prices appear only on `/in/` (enforced by `scripts/test_regions.py`, including the share image and the India-only blog). US and default copy uses the FTC Endorsement Guides and USD; UK uses the ASA/CAP Code, CMA guidance and GBP. Since rule library 2026.12.01 (90 rules, including 27 TikTok rules) the app has market packs that apply when a review selects that audience market: US (9 FTC rules), UK (8 ASA, CAP and CMA rules) and India (5: ASCI, Department of Consumer Affairs, CCPA, SEBI). Say what is checked and cited (e.g. "disclosure wording is checked against FTC guidance and cited to the FTC's own pages"); never say or imply FTC-compliant, ASA-approved, a complete or full rule library, legal certainty, or that Caegis decides which country's rules apply. The readiness verdict never says safe, approved or compliant. Pages outside `/in/` never mention India, Indian languages, ASCI, INR or link to `/in/` (build.py `check_regional` fails the build; the legal pages may name India as the operator's country, and `hreflang` alternates are exempt). TikTok is named on `/`, `/us/` and `/uk/`; `/in/` mentions it only in the FAQ (TikTok is blocked in India) and says so. `scripts/test_regions.py` bans the retired "rolling out / being aligned / not in the rule library yet" wording. CCPA, SEBI and the India-only cautionary tales (CarryMinati, ‘Baap of Chart’) are also /in/ only. Every number and named incident on the home page carries a numbered source (`[n]`, listed under “Sources”; regional sources 7+ live in `src/regions.py`), and illustrative scenarios are labelled as such.

## Design

The site follows the CreatorShield app's landing page and design tokens (`creatorshield/frontend/DESIGN.md`, dark theme): one stylesheet, `src/static/assets/css/styles.css`, and self-hosted Inter (`src/static/assets/fonts/`, Latin subset as WOFF2, SIL OFL — see the `LICENSE.txt` there). The production CSP allows no inline styles, inline scripts or external fonts, so keep every style in the stylesheet (no `style=""` attributes) and every script in `src/static/assets/js/`. Public CTAs go to the demo form or pricing; the app (https://app.caegis.club, login-only pilot access) gets a plain “Sign in” link only.
