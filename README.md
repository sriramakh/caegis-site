# caegis.club

Marketing site for **Caegis**, pre-publish compliance for creator agencies on YouTube and Instagram (the product app is CreatorShield). Pages are built per region — `/` (US-style x-default), `/in/`, `/us/` and `/uk/` — from `src/` with `build.py`. A small lead-capture API lives in `lead-api/`.

This repository is the site source only. It does not include production secrets, lead data, volume dumps, or the built `public/` output. Copy `deploy/.env.example` to `deploy/.env` (mode 600) on the server; never commit `.env`.

## Deploy to production

The live site is at https://caegis.club on the Hostinger VPS (46.28.44.35). Host Caddy serves `/opt/caegis/site/public`. The lead API runs from `deploy/docker-compose.hostcaddy.yml` on `127.0.0.1:8096`, with data in the `caegis_leads` volume.

Do not rsync `deploy/` — the production `.env` stays only on the server. Do not change the outreach sender, its gates, or the CreatorShield stack as part of a site update.

1. Back up the `caegis_leads` volume:

   ```sh
   DEST=/opt/caegis/backups/leads-$(date +%F)
   mkdir -p "$DEST"
   docker run --rm -v caegis_leads:/d -v "$DEST":/b alpine sh -c 'cp -a /d/. /b/'
   ```

2. Rsync this project to `/opt/caegis/site/`, excluding `deploy/`:

   ```sh
   rsync -az --exclude deploy/ --exclude .git --exclude .venv-lead --exclude .local-data --exclude screenshots --exclude shots \
     ./ root@46.28.44.35:/opt/caegis/site/
   ```

3. Build the static site for production:

   ```sh
   cd /opt/caegis/site
   SITE_URL=https://caegis.club python3 build.py
   ```

   Caddy serves `public/` directly, so new pages go live after the build. No Caddy restart is required unless you changed `deploy/Caddyfile.host`.

4. Rebuild and restart the lead API:

   ```sh
   cd /opt/caegis/site/deploy
   docker compose -f docker-compose.hostcaddy.yml up -d --build lead-api
   ```

First-time DNS, TLS and Caddy import steps are in `DEPLOY.md`.

## Local preview

```sh
python3 build.py
python3 -m venv .venv-lead && .venv-lead/bin/pip install -r lead-api/requirements.txt
CADDY=/path/to/caddy scripts/serve-local.sh   # http://localhost:8080
python3 scripts/test_regions.py
```

## Content rules

Only claim features the CreatorShield app has. Hindi, ASCI and INR prices appear only on `/in/`. US and default copy uses the FTC Endorsement Guides and USD; UK uses the ASA/CAP Code, CMA guidance and GBP. FTC/ASA rule-library coverage is rolling out with design partners — do not claim a complete library.
