#!/usr/bin/env bash
# Publish blog-only commits from origin/main to caegis.club. Run every 15 minutes by caegis-blog-publish.timer
# (install: deploy/install-blog-autopublish.sh). The daily article job pushes to main; this publishes it.
#
# Safety: it deploys only when every file changed between the deployed commit (/opt/caegis/site/DEPLOYED_COMMIT) and
# origin/main is under content/blog/ or src/blog/, and only after a full build plus test_regions.py and check_links.py
# pass in the staging clone. Anything else (site code, layout, Caddy, lead API) waits for a manual deploy (README).
# Logs: journalctl -u caegis-blog-publish
set -euo pipefail
# If the deployed commit is current but the live blog files differ from it (a partial manual deploy), it re-syncs them.

STAGING=/opt/caegis/staging-site
SITE=/opt/caegis/site
STATE=/var/lib/caegis-blog-publish
mkdir -p "$STATE"
exec 9>"$STATE/lock"
flock -n 9 || exit 0

cd "$STAGING"
git fetch -q origin main
new=$(git rev-parse origin/main)
deployed=$(cut -d' ' -f1 "$SITE/DEPLOYED_COMMIT")

# Are the live blog sources exactly origin/main's? (A deploy that copied only some files can record a commit in
# DEPLOYED_COMMIT without its articles, so compare the files themselves, not just commit ids.)
tree=$(mktemp -d); trap 'rm -rf "$tree"' EXIT
git archive "$new" src/blog content/blog | tar -x -C "$tree"
blog_in_sync() { diff -rq "$tree/src/blog" "$SITE/src/blog" >/dev/null 2>&1 && diff -rq "$tree/content/blog" "$SITE/content/blog" >/dev/null 2>&1; }

if [ "$new" = "$deployed" ] && blog_in_sync; then exit 0; fi
if [ "$(cat "$STATE/last-skipped" 2>/dev/null)" = "$new" ]; then
  exit 0  # already reported, waiting for a manual deploy or a fix
fi
skip() { echo "$new" > "$STATE/last-skipped"; echo "not published ${new:0:7}: $*"; exit 0; }

if [ "$new" = "$deployed" ]; then
  changed=$( (cd "$tree" && find src/blog content/blog -type f) | sort)  # same commit, blog files missing or stale
else
  git merge-base --is-ancestor "$deployed" "$new" || skip "origin/main does not contain the deployed commit ${deployed:0:7}; deploy by hand"
  changed=$(git diff --name-only "$deployed" "$new")
  outside=$(printf '%s\n' "$changed" | grep -v -E '^(content/blog/|src/blog/)' || true)
  [ -z "$outside" ] || skip "changes outside the blog need a manual deploy: $(echo $outside | head -c 300)"
fi

# Build and test the new commit in the staging clone (its public/ is not served).
git checkout -q --detach "$new"
SITE_URL=https://caegis.club python3 build.py > "$STATE/staging-build.log" 2>&1 || skip "build failed: $(tail -3 "$STATE/staging-build.log")"
python3 scripts/test_regions.py > "$STATE/staging-test.log" 2>&1 || skip "test_regions failed: $(tail -5 "$STATE/staging-test.log")"
python3 scripts/check_links.py >> "$STATE/staging-test.log" 2>&1 || skip "check_links failed: $(tail -5 "$STATE/staging-test.log")"

# Publish: copy only the blog sources, then rebuild the live site (build.py swaps public/ atomically).
backup="$STATE/blog-before-${new:0:7}"
rm -rf "$backup" && mkdir -p "$backup"
cp -a "$SITE/src/blog" "$backup/src-blog" && cp -a "$SITE/content/blog" "$backup/content-blog"
rsync -a --delete "$STAGING/src/blog/" "$SITE/src/blog/"
rsync -a --delete "$STAGING/content/blog/" "$SITE/content/blog/"
cd "$SITE"
if ! (set -a && . /opt/caegis/secrets/site-analytics.env && set +a && SITE_URL=https://caegis.club python3 build.py) > "$STATE/site-build.log" 2>&1; then
  rsync -a --delete "$backup/src-blog/" "$SITE/src/blog/"
  rsync -a --delete "$backup/content-blog/" "$SITE/content/blog/"
  skip "live build failed, blog sources restored: $(tail -3 "$STATE/site-build.log")"
fi
(cd "$STAGING" && git log -1 --format="%H %s" "$new") > "$SITE/DEPLOYED_COMMIT"
find "$STATE" -maxdepth 1 -name 'blog-before-*' -mtime +14 -exec rm -rf {} +
echo "published ${new:0:7}: $(printf '%s\n' "$changed" | grep '^src/blog/' | tr '\n' ' ')"
