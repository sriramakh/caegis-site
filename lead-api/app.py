"""Caegis lead-capture endpoint.

POST /api/lead     JSON or form-urlencoded -> stored in SQLite (+ CSV mirror), optional email notification.
                   interest=checklist (or source=checklist) is the lead-magnet download: only email, consent and
                   edition (in|us|uk) are required, and the JSON reply carries the PDF URL to download.
GET  /api/health   liveness
GET  /api/geo      country/region from the visitor IP (offline DB-IP Lite, no third-party call)

All configuration via environment variables (see .env.example). No third-party calls unless SMTP is configured.
"""
from __future__ import annotations

import csv
import hashlib
import ipaddress
import json
import logging
import os
import re
import smtplib
import sqlite3
import threading
import time
from collections import defaultdict, deque
from datetime import datetime, timezone
from email.message import EmailMessage
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, RedirectResponse
from starlette.datastructures import FormData

log = logging.getLogger("lead-api")
logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO"), format="%(asctime)s %(levelname)s %(message)s")

DATA_DIR = Path(os.environ.get("DATA_DIR", "/data"))
GEO_DB = Path(os.environ.get("GEO_DB", "/app/geo/dbip-country-lite.mmdb"))
DB_PATH = DATA_DIR / "leads.sqlite3"
CSV_PATH = DATA_DIR / "leads.csv"
ALLOWED_ORIGINS = {o.strip().rstrip("/") for o in os.environ.get(
    "ALLOWED_ORIGINS", "https://caegis.club,https://www.caegis.club").split(",") if o.strip()}
THANKS_URL = os.environ.get("THANKS_URL", "/thanks")
RATE_LIMIT_PER_HOUR = int(os.environ.get("RATE_LIMIT_PER_HOUR", "5"))
IP_HASH_SALT = os.environ.get("IP_HASH_SALT", "")
TRUST_PROXY = os.environ.get("TRUST_PROXY", "true").lower() == "true"
MAX_BODY = 16 * 1024

SMTP_HOST = os.environ.get("SMTP_HOST", "")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
SMTP_USER = os.environ.get("SMTP_USER", "")
SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "")
SMTP_STARTTLS = os.environ.get("SMTP_STARTTLS", "true").lower() == "true"
SMTP_SSL = os.environ.get("SMTP_SSL", "false").lower() == "true"
NOTIFY_FROM = os.environ.get("NOTIFY_FROM", "")
NOTIFY_TO = [a.strip() for a in os.environ.get("NOTIFY_TO", "").split(",") if a.strip()]

EMAIL_RE = re.compile(r"^[^\s@<>\"',;]+@[^\s@<>\"',;]+\.[A-Za-z]{2,}$")
COUNTRIES = {"IN", "US", "GB", "OTHER"}
INTERESTS = {"demo", "pilot", "creator", "starter", "pro", "enterprise", "checklist"}
# Lead magnet: "2026 Influencer Disclosure Checklist", one PDF per edition (files live in public/downloads/).
EDITIONS = {"in", "us", "uk"}
EDITION_COUNTRY = {"in": "IN", "us": "US", "uk": "GB"}
CHECKLIST_SLUG = {"in": "india", "us": "us", "uk": "uk"}
CHECKLIST_URL = "/downloads/caegis-influencer-disclosure-checklist-2026-{slug}.pdf"
CHECKLIST_THANKS = "/{edition}/checklist-thanks"
PLATFORMS = {"youtube", "instagram", "other"}
LIMITS = {"name": 120, "email": 254, "company": 160, "role": 120, "creators": 40, "message": 4000, "source_page": 200}
FIELDS = ["id", "created_at", "name", "email", "company", "role", "country", "creators", "platforms",
          "interest", "message", "updates_opt_in", "consent", "source_page", "ip_hash", "user_agent", "edition"]

app = FastAPI(title="Caegis lead API", docs_url=None, redoc_url=None, openapi_url=None)
_db_lock = threading.Lock()
_hits: dict[str, deque[float]] = defaultdict(deque)


def _db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


@app.on_event("startup")
def _init() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with _db() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL,
            name TEXT NOT NULL, email TEXT NOT NULL, company TEXT NOT NULL, role TEXT, country TEXT NOT NULL,
            creators TEXT, platforms TEXT, interest TEXT, message TEXT, updates_opt_in INTEGER NOT NULL DEFAULT 0,
            consent INTEGER NOT NULL, source_page TEXT, ip_hash TEXT, user_agent TEXT, edition TEXT)""")
        cols = {r[1] for r in conn.execute("PRAGMA table_info(leads)")}
        if "edition" not in cols:  # databases created before the checklist lead magnet
            conn.execute("ALTER TABLE leads ADD COLUMN edition TEXT")
            log.info("migrated leads table: added edition column")
    _upgrade_csv()
    log.info("lead-api ready; data=%s origins=%s smtp=%s", DATA_DIR, sorted(ALLOWED_ORIGINS), bool(SMTP_HOST and NOTIFY_TO))


def _upgrade_csv() -> None:
    """Rewrite an older leads.csv whose header lacks newer columns (adds them empty; keeps every row)."""
    if not CSV_PATH.exists():
        return
    with CSV_PATH.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        header = reader.fieldnames or []
        if header == FIELDS:
            return
        rows = list(reader)
    tmp = CSV_PATH.with_suffix(".csv.tmp")
    with tmp.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in FIELDS})
    os.replace(tmp, CSV_PATH)
    log.info("upgraded %s header to %s columns (%s rows kept)", CSV_PATH.name, len(FIELDS), len(rows))


def _client_ip(request: Request) -> str:
    if TRUST_PROXY:
        fwd = request.headers.get("x-forwarded-for", "")
        if fwd:
            return fwd.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _rate_limited(ip: str) -> bool:
    now = time.monotonic()
    q = _hits[ip]
    while q and now - q[0] > 3600:
        q.popleft()
    if len(q) >= RATE_LIMIT_PER_HOUR:
        return True
    q.append(now)
    if len(_hits) > 10000:  # bound memory
        for k in list(_hits)[:5000]:
            _hits.pop(k, None)
    return False


def _origin_ok(request: Request) -> bool:
    origin = request.headers.get("origin") or ""
    if not origin:
        ref = request.headers.get("referer") or ""
        if ref:
            p = urlparse(ref)
            origin = f"{p.scheme}://{p.netloc}"
    # Browsers always send Origin on cross-site POSTs; reject mismatches. Allow missing (curl/no-JS edge cases).
    return not origin or origin.rstrip("/") in ALLOWED_ORIGINS


def _clean(value: Any, limit: int) -> str:
    s = "" if value is None else str(value)
    s = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", s).strip()
    return s[:limit]


def _csv_safe(v: Any) -> Any:
    # Neutralise spreadsheet formula injection in the CSV mirror.
    if isinstance(v, str) and v[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + v
    return v


async def _payload(request: Request) -> tuple[dict[str, Any], bool]:
    ctype = request.headers.get("content-type", "")
    body = await request.body()
    if len(body) > MAX_BODY:
        raise ValueError("Request too large.")
    if "application/json" in ctype:
        data = json.loads(body or b"{}")
        if not isinstance(data, dict):
            raise ValueError("Invalid request.")
        return data, True
    form: FormData = await request.form()
    data: dict[str, Any] = {k: v for k, v in form.items()}
    data["platforms"] = form.getlist("platforms")
    return data, False


def _reply(is_json: bool, status: int, error: str | None = None, extra: dict[str, Any] | None = None,
           redirect: str | None = None):
    if is_json:
        body = {"ok": error is None, **({"error": error} if error else {}), **(extra or {})}
        return JSONResponse(body, status_code=status)
    if error is None:
        return RedirectResponse(redirect or THANKS_URL, status_code=303)
    return JSONResponse({"ok": False, "error": error}, status_code=status)


def _notify(lead: dict[str, Any]) -> None:
    if not (SMTP_HOST and NOTIFY_TO and NOTIFY_FROM):
        return
    msg = EmailMessage()
    if lead.get("interest") == "checklist":
        msg["Subject"] = (f"[Caegis] Checklist download ({str(lead.get('edition', '')).upper()} edition) — "
                          f"{lead['company'] or lead['email']}")
    else:
        msg["Subject"] = f"[Caegis] New {lead['interest'] or 'demo'} request — {lead['company']} ({lead['country']})"
    msg["From"] = NOTIFY_FROM
    msg["To"] = ", ".join(NOTIFY_TO)
    msg["Reply-To"] = lead["email"]
    msg.set_content("\n".join(f"{k}: {lead.get(k, '')}" for k in FIELDS if k not in ("ip_hash",)))
    try:
        if SMTP_SSL:
            s = smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=15)
        else:
            s = smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=15)
            if SMTP_STARTTLS:
                s.starttls()
        with s:
            if SMTP_USER:
                s.login(SMTP_USER, SMTP_PASSWORD)
            s.send_message(msg)
        log.info("notification sent for lead %s", lead["id"])
    except Exception:  # noqa: BLE001 — the lead is already stored; never fail the request on email
        log.exception("notification email failed for lead %s", lead["id"])



_geo_reader = None
_geo_lock = threading.Lock()
COUNTRY_TO_REGION = {"IN": "in", "US": "us", "GB": "uk", "UK": "uk"}


def _geo_lookup(ip: str) -> tuple[str | None, str | None]:
    """Return (iso country code, site region) for a public IP, else (None, None)."""
    global _geo_reader
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return None, None
    if not addr.is_global:
        return None, None
    if not GEO_DB.is_file():
        return None, None
    try:
        import maxminddb
    except ImportError:
        log.warning("maxminddb is not installed; /api/geo will not resolve countries")
        return None, None
    with _geo_lock:
        if _geo_reader is None:
            try:
                _geo_reader = maxminddb.open_database(GEO_DB)
                log.info("opened geo database %s", GEO_DB)
            except Exception:  # noqa: BLE001
                log.exception("failed to open geo database %s", GEO_DB)
                return None, None
        reader = _geo_reader
    try:
        rec = reader.get(ip)
    except Exception:  # noqa: BLE001
        log.exception("geo lookup failed for a client IP")
        return None, None
    if not rec:
        return None, None
    country = None
    if isinstance(rec, dict):
        country = (rec.get("country") or {}).get("iso_code") or rec.get("country_code")
    country = str(country).upper() if country else None
    if country == "UK":
        country = "GB"
    return country, COUNTRY_TO_REGION.get(country)


@app.get("/api/health")
def health() -> dict[str, bool]:
    return {"ok": True}

@app.get("/api/geo")
def geo(request: Request):
    ip = _client_ip(request)
    country, region = _geo_lookup(ip)
    return JSONResponse(
        {"country": country, "region": region, "source": "ip"},
        headers={"Cache-Control": "private, max-age=300"},
    )



@app.post("/api/lead")
async def create_lead(request: Request):
    is_json = "application/json" in request.headers.get("content-type", "")
    if not _origin_ok(request):
        return _reply(True, 403, "Forbidden origin.")
    ip = _client_ip(request)
    if _rate_limited(ip):
        return _reply(is_json, 429, "Too many requests. Please try again later.")
    try:
        data, is_json = await _payload(request)
    except (ValueError, json.JSONDecodeError):
        return _reply(is_json, 400, "Invalid request.")

    interest = _clean(data.get("interest"), 20).lower() or "demo"
    if _clean(data.get("source"), 20).lower() == "checklist":
        interest = "checklist"
    is_checklist = interest == "checklist"
    edition = _clean(data.get("edition"), 5).lower()

    if _clean(data.get("website"), 200):  # honeypot: pretend success, store nothing
        log.info("honeypot hit from %s", ip)
        if is_checklist and edition in EDITIONS:
            return _reply(is_json, 200, extra={"download": CHECKLIST_URL.format(slug=CHECKLIST_SLUG[edition])},
                          redirect=CHECKLIST_THANKS.format(edition=edition))
        return _reply(is_json, 200)

    lead = {k: _clean(data.get(k), n) for k, n in LIMITS.items()}
    lead["email"] = lead["email"].lower()
    country = _clean(data.get("country"), 10).upper()
    if is_checklist and not country and edition in EDITIONS:
        country = EDITION_COUNTRY[edition]
    platforms = data.get("platforms") or []
    if isinstance(platforms, str):
        platforms = [platforms]
    platforms = sorted({_clean(p, 20).lower() for p in platforms} & PLATFORMS)
    consent = str(data.get("consent", "")).lower() in ("yes", "true", "on", "1")
    updates = str(data.get("updates", "")).lower() in ("yes", "true", "on", "1")

    errors = []
    if is_checklist:
        # Lead magnet: name and company are optional; the edition picks the PDF.
        if edition not in EDITIONS:
            errors.append("edition")
    else:
        edition = ""
        if len(lead["name"]) < 2:
            errors.append("name")
        if len(lead["company"]) < 2:
            errors.append("company")
    if not EMAIL_RE.match(lead["email"]):
        errors.append("email")
    if country not in COUNTRIES:
        errors.append("country")
    if interest not in INTERESTS:
        interest = "demo"
    if not consent:
        errors.append("consent")
    if errors:
        return _reply(is_json, 422, "Please check: " + ", ".join(errors) + ".")

    ua = _clean(request.headers.get("user-agent"), 300)
    ip_hash = hashlib.sha256((IP_HASH_SALT + ip).encode()).hexdigest()[:16]
    row = {
        **lead, "country": country, "interest": interest, "platforms": ",".join(platforms),
        "updates_opt_in": int(updates), "consent": 1, "ip_hash": ip_hash, "user_agent": ua, "edition": edition or None,
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    cols = [c for c in FIELDS if c != "id"]
    with _db_lock:
        with _db() as conn:
            cur = conn.execute(f"INSERT INTO leads ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})",
                               [row[c] for c in cols])
            row["id"] = cur.lastrowid
        new_file = not CSV_PATH.exists()
        with CSV_PATH.open("a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            if new_file:
                w.writeheader()
            w.writerow({k: _csv_safe(row.get(k, "")) for k in FIELDS})
    log.info("lead %s stored (%s, %s%s)", row["id"], country, interest, f", {edition}" if edition else "")
    threading.Thread(target=_notify, args=(row,), daemon=True).start()
    if is_checklist:
        return _reply(is_json, 200, extra={"download": CHECKLIST_URL.format(slug=CHECKLIST_SLUG[edition]), "edition": edition},
                      redirect=CHECKLIST_THANKS.format(edition=edition))
    return _reply(is_json, 200)
