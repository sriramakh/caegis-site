# Deploying caegis.club to the Hostinger VPS (46.28.44.35)

Status: **LIVE since 2026-11-12** at https://caegis.club (Let's Encrypt certs via the host Caddy).

**How it actually runs on srv1351584:** a host-level systemd Caddy (v2.11) already owns 80/443 for other sites
(thestorymama, shelfready, pricealert, krishtel...). So instead of the bundled `caddy` container, the site is folded into the
host Caddy: `/etc/caddy/Caddyfile` ends with `import /opt/caegis/site/deploy/Caddyfile.host` (backup of the original:
`/etc/caddy/Caddyfile.bak.pre-caegis-*`). The lead API runs alone via
`docker compose -f deploy/docker-compose.hostcaddy.yml up -d --build` on `127.0.0.1:8096` (volume `caegis_leads`).
Use `docker compose -f docker-compose.hostcaddy.yml ...` for all lead-api commands below. After Caddyfile.host edits:
`caddy validate --config /etc/caddy/Caddyfile && systemctl reload caddy`. Rollback: remove the import line, reload, and
`docker compose -f docker-compose.hostcaddy.yml down`. The steps below describe the standalone (own-Caddy) variant.

## What runs where

| Hostname | Served by | Notes |
|---|---|---|
| `caegis.club` | Caddy → static files in `public/` | Automatic HTTPS |
| `www.caegis.club` | Caddy | 301 → `https://caegis.club` |
| `caegis.club/api/lead` | Caddy → `lead-api` (FastAPI) | SQLite + CSV in the `leads` volume, optional email notification |
| `app.caegis.club` | Caddy | Placeholder text until the CreatorShield app stack is connected (step 6) |

Only Caddy publishes ports (80, 443 tcp/udp). Everything else stays on the internal `caegis_edge` network.

## 0. Before you start (checklist)

1. Domains registered in hPanel: `caegis.club` (and `trycaegis.com` for outreach mail — not used by this stack).
2. DNS (hPanel → Domains → caegis.club → DNS):
   - `A  @    46.28.44.35`
   - `A  www  46.28.44.35`
   - `A  app  46.28.44.35`
   - Remove any default Hostinger parking `A`/`CNAME` records for `@`/`www`. Don't touch MX/TXT records you add for email.
   - Optional: `CAA @ 0 issue "letsencrypt.org"`.
3. On the VPS, confirm ports 80/443 are free: `sudo ss -ltnp '( sport = :80 or sport = :443 )'`.
   If something already listens there (nginx, another Caddy, an existing CreatorShield gateway, Hostinger's panel stack),
   decide whether to stop it or fold it into `deploy/Caddyfile` first. The repo's `deploy/README.md` mentions a test
   instance at `/opt/creatorshield` on port 8095 — that one doesn't conflict, but check.
4. Firewall (Hostinger VPS firewall in hPanel and/or `ufw`): allow 22, 80/tcp, 443/tcp, 443/udp.

## 1. Copy the project to the server

```sh
# from the machine that has this folder
rsync -az --exclude .venv-lead --exclude .local-data --exclude screenshots \
  /workspace/caegis-site/ root@46.28.44.35:/opt/caegis/site/
```
(or push it to a private git repo and `git clone` on the server.)

## 2. Build the static site for production

```sh
cd /opt/caegis/site
SITE_URL=https://caegis.club python3 build.py          # writes public/
# with self-hosted analytics (optional, see "Analytics" below):
# SITE_URL=https://caegis.club ANALYTICS_PROVIDER=plausible ANALYTICS_SRC=https://stats.caegis.club/js/script.js python3 build.py
```

## 3. Configure secrets

```sh
cd /opt/caegis/site/deploy
cp .env.example .env && chmod 600 .env
sed -i "s/^IP_HASH_SALT=.*/IP_HASH_SALT=$(openssl rand -hex 32)/" .env
# edit ACME_EMAIL, and SMTP_* / NOTIFY_* if you want an email per lead
```

## 4. Start it

```sh
cd /opt/caegis/site/deploy
docker compose config --quiet          # validates env + YAML
docker compose up -d --build
docker compose logs -f caddy           # watch certificates being issued (needs DNS from step 0)
```

## 5. Verify

```sh
curl -sI https://caegis.club | head -1                 # 200
curl -s https://caegis.club/in/ | grep -c Hindi        # India variant
curl -s https://caegis.club/us/ | grep -c Hindi        # should be 0
curl -s https://caegis.club/api/geo                   # {"country", "region", "source":"ip"}
curl -sI https://www.caegis.club | grep -i location   # https://caegis.club/
curl -s https://caegis.club/api/health                 # {"ok":true}
curl -s https://caegis.club/sitemap.xml | head
```
Then submit the form at https://caegis.club/demo once and confirm the row:
```sh
docker compose exec lead-api python -c "import sqlite3;print(sqlite3.connect('/data/leads.sqlite3').execute('select id,created_at,email,company,interest from leads').fetchall())"
docker compose cp lead-api:/data/leads.csv ./leads.csv   # export
```

## 6. Connect app.caegis.club to the CreatorShield app (when ready)

Uses the repo's own `compose.pilot.yml` (one agency per installation) with the override `deploy/creatorshield.edge.yml`,
which disables the repo's gateway (Caddy owns 80/443) and attaches `api`/`frontend` to `caegis_edge` as `cs-api` / `cs-frontend`.

```sh
git clone https://github.com/sriramakh/creatorshield.git /opt/caegis/creatorshield
# private env per deploy/README.md in that repo: PILOT_USERNAME, PILOT_PASSWORD_HASH, TOKEN_ENCRYPTION_KEY, AI keys...
install -d -m 700 /opt/caegis/secrets
#   /opt/caegis/secrets/app.env          (mode 600, the app's env file)
#   /opt/caegis/secrets/app.compose.env  (mode 600) containing:
#     AGENCY_ID=<unique id>
#     PILOT_DOMAIN=app.caegis.club
#     PILOT_ENV_FILE=/opt/caegis/secrets/app.env
#     PILOT_DB_PASSWORD=<openssl rand -hex 24>
cd /opt/caegis/creatorshield
docker compose -p caegis_app --env-file /opt/caegis/secrets/app.compose.env \
  -f compose.pilot.yml -f /opt/caegis/site/deploy/creatorshield.edge.yml up -d --build
```
Then in `deploy/Caddyfile`, in the `app.{$SITE_DOMAIN}` block, delete the `respond` line, uncomment the proxy block, and
`docker compose exec caddy caddy reload --config /etc/caddy/Caddyfile`. OAuth callbacks become
`https://app.caegis.club/api/connections/<platform>/callback`.

Note: one `compose.pilot.yml` stack = one agency. For multiple pilot agencies, run one project per agency with a distinct
`-p` name, a distinct hostname (e.g. `acme.caegis.club`) and add a matching Caddy site block with distinct network aliases.

## Analytics (optional, privacy-friendly)

The site ships with **no analytics** by default. To enable a self-hosted, cookieless tool:
1. Run Plausible CE or Umami on the VPS (e.g. at `stats.caegis.club`, add an `A stats` record and a Caddy site block
   `stats.{$SITE_DOMAIN} { reverse_proxy plausible:8000 }`).
2. Rebuild with `ANALYTICS_PROVIDER` / `ANALYTICS_SRC` (and `ANALYTICS_SITE_ID` for Umami).
3. Set `ANALYTICS_ORIGIN=https://stats.caegis.club` in `deploy/.env` so the CSP allows it, then `docker compose up -d`.
`assets/js/main.js` already sends events (`cta_*`, `lead_submit`) through `window.caegisTrack` if a tool is loaded.

## Updating the site

```sh
cd /opt/caegis/site && git pull   # or rsync again
SITE_URL=https://caegis.club python3 build.py   # Caddy serves public/ directly; no restart needed
```

## Backups

The `caegis_leads` volume holds `leads.sqlite3` and `leads.csv`. Example nightly copy:
`docker run --rm -v caegis_leads:/d -v /opt/caegis/backups:/b alpine sh -c 'cp /d/leads.sqlite3 /b/leads-$(date +%F).sqlite3'`

## Rollback

`docker compose down` stops the site (volumes and certificates are kept).
