#!/usr/bin/env bash
# Build the site for localhost and serve it with Caddy (:8080) + the lead API (:8081).
# Needs: python3 (with lead-api/requirements.txt installed in .venv-lead), a `caddy` binary on PATH or CADDY=/path/to/caddy.
set -euo pipefail
cd "$(dirname "$0")/.."
SITE_URL=http://localhost:8080 python3 build.py
mkdir -p .local-data
APP_ENV=development DATA_DIR=$PWD/.local-data ALLOWED_ORIGINS=http://localhost:8080 IP_HASH_SALT=local TRUST_PROXY=true RATE_LIMIT_PER_HOUR=50 \
  .venv-lead/bin/uvicorn --app-dir lead-api app:app --host 127.0.0.1 --port 8081 &
API_PID=$!
trap 'kill $API_PID 2>/dev/null' EXIT
SITE_ROOT=$PWD/public "${CADDY:-caddy}" run --config scripts/Caddyfile.local --adapter caddyfile
