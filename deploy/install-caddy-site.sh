#!/usr/bin/env bash
# Install deploy/Caddyfile.host into the HOST Caddy safely (production). Run on the VPS as root:
#   /opt/caegis/site/deploy/install-caddy-site.sh
#
# 1. validates the main Caddyfile with the NEW site file (and the env from /etc/caddy/caegis.env) in a temp dir;
# 2. only if that passes, atomically replaces /etc/caddy/caegis.caddy and reloads caddy.
# A bad Caddyfile.host therefore never reaches the live config (other sites on this Caddy keep working).
set -euo pipefail

SRC="$(cd "$(dirname "$0")" && pwd)/Caddyfile.host"
MAIN="${CADDY_MAIN:-/etc/caddy/Caddyfile}"
LIVE="${CADDY_SITE_FILE:-/etc/caddy/caegis.caddy}"
ENV_FILE="${CADDY_ENV_FILE:-/etc/caddy/caegis.env}"

grep -qE "^[[:space:]]*import[[:space:]]+${LIVE//./\\.}[[:space:]]*$" "$MAIN" \
  || { echo "error: $MAIN must contain the line: import $LIVE (see DEPLOY.md, one-time setup)" >&2; exit 1; }
[ -r "$ENV_FILE" ] || { echo "error: missing $ENV_FILE (ACME_EMAIL=..., ANALYTICS_ORIGIN=...)" >&2; exit 1; }

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
cp "$SRC" "$tmp/caegis.caddy"
sed -E "s#^([[:space:]]*import[[:space:]]+)${LIVE//./\\.}[[:space:]]*\$#\\1$tmp/caegis.caddy#" "$MAIN" > "$tmp/Caddyfile"

set -a
# shellcheck disable=SC1090
. "$ENV_FILE"
set +a
[ -n "${ACME_EMAIL:-}" ] || { echo "error: ACME_EMAIL is empty in $ENV_FILE" >&2; exit 1; }

# Validate from the main config's directory so its relative imports resolve as they do for the service.
(cd "$(dirname "$MAIN")" && caddy validate --config "$tmp/Caddyfile" --adapter caddyfile)

install -m 0644 "$SRC" "$LIVE.new"
mv -f "$LIVE.new" "$LIVE"
systemctl reload caddy
echo "installed $SRC -> $LIVE and reloaded caddy"
