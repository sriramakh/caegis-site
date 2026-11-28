#!/usr/bin/env python3
"""Cookie-free traffic summary for caegis.club from Caddy's JSON access log.
Usage (from the box):
  ssh "$DEPLOY_HOST" 'cat /var/log/caddy/caegis.club.access.log*' | python3 traffic_report.py [--days 7]
  (DEPLOY_HOST is your SSH target for the VPS, e.g. root@<vps-ip>; put the key in ~/.ssh/config)
Counts page views (HTML GETs with status 200), unique visitors (IP+UA hash per day),
top pages, referrers and countries if a CF/geo header exists. Bots are filtered by UA."""
import sys, json, hashlib, argparse, re, time
from collections import Counter
ap = argparse.ArgumentParser(); ap.add_argument("--days", type=int, default=7); a = ap.parse_args()
since = time.time() - a.days * 86400
BOT = re.compile(r"bot|crawl|spider|slurp|curl|wget|python|httpx|go-http|headless|preview|monitor|scan|facebookexternalhit|meta-external", re.I)
pv = Counter(); refs = Counter(); visitors = set(); forms = 0; days = Counter()
for line in sys.stdin:
    try: e = json.loads(line)
    except Exception: continue
    ts = e.get("ts", 0)
    if ts < since: continue
    r = e.get("request", {}); h = r.get("headers", {})
    ua = (h.get("User-Agent") or [""])[0]
    uri = r.get("uri", "").split("?")[0]
    if r.get("method") == "POST" and uri.startswith("/api/") and e.get("status") in (200, 201, 202):
        forms += 1
    if BOT.search(ua) or r.get("method") != "GET" or e.get("status") != 200: continue
    if uri.startswith(("/assets/", "/api/")) or re.search(r"\.(png|jpg|svg|ico|css|js|xml|txt|webp|woff2?)$", uri): continue
    day = time.strftime("%Y-%m-%d", time.gmtime(ts + 19800))
    pv[uri] += 1; days[day] += 1
    visitors.add(hashlib.sha256(f"{day}|{r.get('client_ip')}|{ua}".encode()).hexdigest())
    ref = (h.get("Referer") or [""])[0]
    if ref and "caegis.club" not in ref: refs[re.sub(r"^https?://([^/]+).*", r"\1", ref)] += 1
print(f"Last {a.days} days (IST): {sum(pv.values())} page views, {len(visitors)} visitor-days, {forms} form/API submissions")
print("By day:", dict(sorted(days.items())))
print("Top pages:", pv.most_common(10))
print("Top referrers:", refs.most_common(10))
