# Deploying caegis.club

Status: **live since 2026-11-12** at https://caegis.club (Let's Encrypt certificates via the host Caddy).

**Production layout (the path documented here):** the VPS already runs a host-level **systemd Caddy (v2.11)** that owns
ports 80/443 for several other sites. The Caegis site block is folded into it:

| Piece | Where | Notes |
|---|---|---|
| Caddy site block | `/etc/caddy/caegis.caddy`, imported by `/etc/caddy/Caddyfile` | Installed from `deploy/Caddyfile.host` by `deploy/install-caddy-site.sh` (validates first) |
| Caddy settings | `/etc/caddy/caegis.env` | `ACME_EMAIL`, `ANALYTICS_ORIGIN`; loaded into the caddy service by a systemd drop-in |
| Static site | `/opt/caegis/site/public` | Built on the server by `build.py` (atomic directory swap) |
| Lead API | `docker compose -f deploy/docker-compose.hostcaddy.yml` → `127.0.0.1:8096` | SQLite + CSV in the `caegis_leads` volume, optional email notification |
| Lead API secrets | `/opt/caegis/site/deploy/.env` (mode 600) | Never in git, never rsynced |
| CreatorShield app | `/opt/caegis/creatorshield` + `deploy/creatorshield.hostcaddy.yml` → `127.0.0.1:8097` / `:8098` | Step 7; secrets in `/opt/caegis/secrets` |

| Hostname | Served by |
|---|---|
| `caegis.club` | Host Caddy → `public/`; `/api/*` → lead API |
| `www.caegis.club` | 301 → `https://caegis.club` |
| `app.caegis.club` | Host Caddy → CreatorShield app (login on every request), live since 2026-11-30 |
| `trycaegis.com`, `www.trycaegis.com` | 301 → `https://caegis.club` (outreach sending domain) |

Placeholders used below: `DEPLOY_HOST` is your SSH target (`export DEPLOY_HOST=root@<vps-ip>`, key in `~/.ssh/config`),
`<vps-ip>` is the server's public IPv4 address, `CREATORSHIELD_REPO` is the CreatorShield git URL.

**Never run `docker compose` in `deploy/` without `-f docker-compose.hostcaddy.yml` on the production server.** The
default `docker-compose.yml` is the standalone variant (appendix): it starts a second Caddy that cannot bind 80/443 and
recreates `lead-api` without its loopback port, which takes `/api/*` down.

## 0. Before you start (one time)

1. Domains registered: `caegis.club` (and `trycaegis.com` for outreach mail).
2. DNS for `caegis.club`: `A @ <vps-ip>`, `A www <vps-ip>`, `A app <vps-ip>`. Remove any registrar parking `A`/`CNAME`
   records for `@`/`www`; don't touch MX/TXT records you add for email. Optional: `CAA @ 0 issue "letsencrypt.org"`.
3. Firewall: allow 22, 80/tcp, 443/tcp, 443/udp. Nothing else needs to be public — every container port is on loopback.

## 1. Copy the project to the server

```sh
ssh "$DEPLOY_HOST" 'mkdir -p /opt/caegis/site'
rsync -az --delete \
  --exclude /.git/ --exclude /deploy/.env --exclude /public/ --exclude '/.public-build-*' \
  --exclude '/.venv*/' --exclude /.local-data/ --exclude /screenshots/ --exclude /shots/ \
  --exclude /lead-magnet/build/ --exclude __pycache__/ --exclude .pytest_cache/ \
  ./ "$DEPLOY_HOST:/opt/caegis/site/"
```

Run it from the repository root; add `--dry-run --itemize-changes` first to see what `--delete` would remove. The
excludes keep server-only files (`deploy/.env`, the built `public/`) safe from `--delete`.

## 2. Lead API secrets

```sh
cd /opt/caegis/site/deploy
cp .env.example .env && chmod 600 .env
sed -i "s/^IP_HASH_SALT=.*/IP_HASH_SALT=$(openssl rand -hex 32)/" .env
# edit SMTP_* / NOTIFY_* if you want an email per lead; retention defaults: 24 months (demo), 12 months (checklist)
```

The lead API **refuses to start** while `IP_HASH_SALT` is empty or `change-me`.

## 3. Host Caddy (one time)

```sh
# settings for the Caegis block (no secrets)
install -m 640 -g caddy /opt/caegis/site/deploy/caddy.env.example /etc/caddy/caegis.env
${EDITOR:-nano} /etc/caddy/caegis.env               # ACME_EMAIL=<role mailbox>; ANALYTICS_ORIGIN empty for now

# load it into the caddy service
mkdir -p /etc/systemd/system/caddy.service.d
printf '[Service]\nEnvironmentFile=/etc/caddy/caegis.env\n' > /etc/systemd/system/caddy.service.d/caegis-env.conf
systemctl daemon-reload

# point the main Caddyfile at the installed copy (replaces any older `import /opt/caegis/site/deploy/Caddyfile.host`)
cp /etc/caddy/Caddyfile /etc/caddy/Caddyfile.bak.$(date +%F)
sed -i '\#^import /opt/caegis/site/deploy/Caddyfile.host#d' /etc/caddy/Caddyfile
grep -q '^import /etc/caddy/caegis.caddy$' /etc/caddy/Caddyfile || echo 'import /etc/caddy/caegis.caddy' >> /etc/caddy/Caddyfile
touch /etc/caddy/caegis.caddy

# validate + install + reload (systemd reads EnvironmentFile for each ExecReload, so no restart is needed)
bash /opt/caegis/site/deploy/install-caddy-site.sh
```

From now on every change to `deploy/Caddyfile.host` goes live only through `install-caddy-site.sh`: it validates the
whole Caddy config with the new file (and `/etc/caddy/caegis.env` loaded) in a temporary directory and only then
replaces `/etc/caddy/caegis.caddy` and reloads. If validation fails, the live config is untouched.
Rollback: remove the `import /etc/caddy/caegis.caddy` line, `systemctl reload caddy`, and
`docker compose -f docker-compose.hostcaddy.yml down` in `/opt/caegis/site/deploy`.

## 4. Build and start

```sh
cd /opt/caegis/site && set -a && . /opt/caegis/secrets/site-analytics.env && set +a && SITE_URL=https://caegis.club python3 build.py
cd deploy && docker compose -f docker-compose.hostcaddy.yml up -d --build
docker compose -f docker-compose.hostcaddy.yml logs --tail 20 lead-api
```

## 5. Verify

```sh
curl -sI https://caegis.club | head -1                                  # 200
curl -s https://caegis.club/in/ | grep -c Hindi                         # India variant
curl -s https://caegis.club/us/ | grep -c -E 'Hindi|ASCI|₹'             # 0
curl -s https://caegis.club/api/geo                                     # your country, e.g. {"country":"IN","region":"in",...}
curl -sI https://www.caegis.club | grep -i location                     # https://caegis.club/
curl -sI https://caegis.club/blog | grep -i location                    # /in/blog
curl -s https://caegis.club/api/health                                  # {"ok":true}
curl -s https://caegis.club/sitemap.xml | head
curl -sI https://caegis.club | grep -i content-security-policy
```

If `/api/geo` returns `"country":null` for your own public IP, or the API logs "ignoring X-Forwarded-For from untrusted
peer", set `TRUSTED_PROXIES` in `deploy/.env` to include the peer it names and re-run step 4's `up -d`. Otherwise all
visitors share one rate-limit bucket. The default trusts loopback and Docker's `172.16.0.0/12` and `192.168.0.0/16`
pools; on the production VPS the lead API's network is `192.168.0.0/20`, and `deploy/.env` sets it explicitly.

Then submit https://caegis.club/demo once and confirm the row:

```sh
cd /opt/caegis/site/deploy
docker compose -f docker-compose.hostcaddy.yml exec lead-api python -c "import sqlite3;print(sqlite3.connect('/data/leads.sqlite3').execute('select id,created_at,email,company,interest,user_agent from leads order by id desc limit 3').fetchall())"
docker compose -f docker-compose.hostcaddy.yml cp lead-api:/data/leads.csv ./leads.csv   # export (delete after use)
```

## 6. Analytics (self-hosted Umami, cookieless)

Since 2026-12-01 caegis.club and app.caegis.club send page views and a few events to the **Umami** instance that
already runs on this server for other sites (`/opt/umami`, `127.0.0.1:3001`; dashboard at analytics.thestorymama.club
or analytics.shelfready.app, sites "Caegis site" and "Caegis app"). Umami sets no cookies and stores nothing in the
browser, so no consent banner is needed; the privacy policy describes it.

- **First-party:** both sites load `/u/script.js` and post to `/u/api/send`. The host Caddy (`(umami_proxy)` in
  `deploy/Caddyfile.host`) forwards only those two paths to Umami, so script-src and connect-src stay `'self'`,
  `ANALYTICS_ORIGIN` stays empty, and the Umami dashboard is not reachable through caegis.club.
- **Site build:** the website ID lives in `/opt/caegis/secrets/site-analytics.env`
  (`ANALYTICS_PROVIDER=umami`, `ANALYTICS_SRC=/u/script.js`, `ANALYTICS_SITE_ID=<uuid>`, `ANALYTICS_DOMAIN=caegis.club`).
  Build with it, or the pages ship without analytics:
  `cd /opt/caegis/site && set -a && . /opt/caegis/secrets/site-analytics.env && set +a && SITE_URL=https://caegis.club python3 build.py`
- **App:** `ANALYTICS_WEBSITE_ID` and `ANALYTICS_DOMAINS=app.caegis.club` in `/opt/caegis/secrets/app.env`.
- **Events** (`assets/js/main.js`; every event carries `page` and any `utm_*` tags in the current link):
  `lead_submit` (demo form accepted), `checklist_submit` (checklist form accepted), `checklist_download`,
  `pricing_cta_click` (`cta` = which button), `app_sign_in_click` (the site's Sign in link), and the remaining
  `cta_*` clicks by name. The app sends `app_sign_in` when a visit enters the app from outside it (the app's login is
  the browser's own prompt, which pages cannot see). Umami's UTM report groups visits by `utm_source`/`utm_campaign`.
- `data-domains` keeps local and staging builds from sending events.

## 7. Connect app.caegis.club to the CreatorShield app

Uses the app repo's `compose.pilot.yml` (one agency per installation) with `deploy/creatorshield.hostcaddy.yml`, which
disables the repo's own gateway (the host Caddy owns 80/443) and publishes `api` on `127.0.0.1:8097` and `frontend` on
`127.0.0.1:8098` — the host Caddy is not a container, so it reaches the app through loopback ports, not Docker aliases.

```sh
git clone "$CREATORSHIELD_REPO" /opt/caegis/creatorshield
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
  -f compose.pilot.yml -f /opt/caegis/site/deploy/creatorshield.hostcaddy.yml up -d --build
curl -sI http://127.0.0.1:8098 | head -1        # frontend answers on loopback
```

`deploy/Caddyfile.host` proxies `app.caegis.club` to those ports (done on 2026-11-30); after changing that block,
rsync (README step 2) and run `bash /opt/caegis/site/deploy/install-caddy-site.sh`.

Update the app with the same compose command after `git -C /opt/caegis/creatorshield fetch && git -C /opt/caegis/creatorshield checkout origin/main`
(the API applies migrations on start). Back up first: `docker exec caegis_app-postgres-1 pg_dump -U creatorshield -d creatorshield -Fc`
and the `caegis_app_media` volume.
OAuth callbacks become `https://app.caegis.club/api/connections/<platform>/callback`.

One `compose.pilot.yml` stack = one agency. For more pilot agencies, run one project per agency with a distinct `-p`
name, a copy of `creatorshield.hostcaddy.yml` with two other free loopback ports, a distinct hostname
(e.g. `acme.caegis.club`) and a matching site block in `Caddyfile.host`.

## Updating the site

Follow README → "Deploy to production" (backup, rsync with `--delete`, build, install Caddy changes if any, restart the
lead API). Static changes go live when `build.py` swaps `public/`; no Caddy reload is needed for them.

## Data, retention and logs

- The `caegis_leads` volume holds `leads.sqlite3` and `leads.csv`. The API deletes leads automatically on start-up and
  daily: demo/pilot/plan requests after `LEAD_RETENTION_MONTHS` (24), checklist downloads after
  `CHECKLIST_RETENTION_MONTHS` (12) — the periods stated in the privacy policy. Change both together.
- The API stores only a salted IP hash and a coarse browser/OS family, never the full user-agent.
- Caddy access logs (`/var/log/caddy/caegis.club.access.log*`) contain full IPs; rotated files are deleted after
  30 days (`roll_keep_for 720h`), matching the privacy policy.
- Backups inherit the same rules: delete backup copies older than the retention period. Example nightly copy that keeps
  30 days of backups:
  `docker run --rm -v caegis_leads:/d -v /opt/caegis/backups:/b alpine sh -c 'cp /d/leads.sqlite3 /b/leads-$(date +%F).sqlite3 && find /b -name "leads-*.sqlite3" -mtime +30 -delete'`

## Appendix: standalone variant (alternative, not production)

For a fresh server with nothing on 80/443, `deploy/docker-compose.yml` runs Caddy in a container (`deploy/Caddyfile`)
in front of the lead API, and `deploy/creatorshield.edge.yml` attaches the app to that Caddy's `caegis_edge` network as
`cs-api` / `cs-frontend`.

```sh
cd /opt/caegis/site/deploy
cp .env.example .env && chmod 600 .env    # set IP_HASH_SALT, SITE_DOMAIN, ACME_EMAIL, ANALYTICS_ORIGIN
docker compose config --quiet && docker compose up -d --build
docker compose logs -f caddy              # watch certificates being issued
# after every site rebuild (build.py replaces public/): docker compose restart caddy
```

For the app: `-f compose.pilot.yml -f /opt/caegis/site/deploy/creatorshield.edge.yml`, then switch the `app.` block in
`deploy/Caddyfile` and `docker compose exec caddy caddy reload --config /etc/caddy/Caddyfile`. Rollback:
`docker compose down` (volumes and certificates are kept).
