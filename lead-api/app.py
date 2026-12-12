"""Caegis lead-capture endpoint.

POST /api/lead     JSON or form-urlencoded -> stored in SQLite (+ CSV mirror), optional email notification.
                   interest=checklist (or source=checklist) is the lead-magnet download: only email, consent and
                   edition (in|us|uk) are required, and the JSON reply carries the PDF URL to download.
                   Plain (no-JS) form posts always get a 303 to a regional HTML page (thanks / form-error).
GET  /api/health   liveness
GET  /api/geo      country/region from the visitor IP (offline DB-IP Lite, no third-party call)

All configuration via environment variables (see deploy/.env.example). No third-party calls unless SMTP is configured.
Personal data is minimised: the IP is stored only as a salted HMAC, the user-agent only as a coarse browser/OS
family, and leads are purged automatically after LEAD_RETENTION_MONTHS / CHECKLIST_RETENTION_MONTHS.
"""
from __future__ import annotations

import asyncio
import csv
import hashlib
import hmac
import ipaddress
import json
import logging
import os
import re
import smtplib
import sqlite3
import threading
import time
from collections import deque
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from email.message import EmailMessage
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlparse

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, RedirectResponse
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import FormData, UploadFile

log = logging.getLogger("lead-api")
logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO"), format="%(asctime)s %(levelname)s %(message)s")


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, str(default)))
    except ValueError:
        raise RuntimeError(f"{name} must be an integer") from None


APP_ENV = os.environ.get("APP_ENV", "production").strip().lower()
DATA_DIR = Path(os.environ.get("DATA_DIR", "/data"))
GEO_DB = Path(os.environ.get("GEO_DB", "/app/geo/dbip-country-lite.mmdb"))
DB_PATH = DATA_DIR / "leads.sqlite3"
CSV_PATH = DATA_DIR / "leads.csv"
ALLOWED_ORIGINS = {o.strip().rstrip("/") for o in os.environ.get(
    "ALLOWED_ORIGINS", "https://caegis.club,https://www.caegis.club").split(",") if o.strip()}
THANKS_URL = os.environ.get("THANKS_URL", "/thanks")
FORM_ERROR_URL = os.environ.get("FORM_ERROR_URL", "/form-error")
RATE_LIMIT_PER_HOUR = _env_int("RATE_LIMIT_PER_HOUR", 5)          # accepted (or honeypot) submissions per client
INVALID_LIMIT_PER_HOUR = _env_int("INVALID_LIMIT_PER_HOUR", 30)   # rejected submissions per client
IP_HASH_SALT = os.environ.get("IP_HASH_SALT", "")
TRUST_PROXY = os.environ.get("TRUST_PROXY", "true").lower() == "true"
# Only peers in these networks may set X-Forwarded-For (Caddy on loopback / the Docker bridge).
TRUSTED_PROXIES = [ipaddress.ip_network(n.strip(), strict=False) for n in os.environ.get(
    "TRUSTED_PROXIES", "127.0.0.0/8,::1/128,172.16.0.0/12,192.168.0.0/16").split(",") if n.strip()]
LEAD_RETENTION_MONTHS = _env_int("LEAD_RETENTION_MONTHS", 24)       # demo / pilot / plan requests; 0 = keep
CHECKLIST_RETENTION_MONTHS = _env_int("CHECKLIST_RETENTION_MONTHS", 12)  # checklist downloads; 0 = keep
PURGE_INTERVAL_SECONDS = _env_int("PURGE_INTERVAL_SECONDS", 86400)
MAX_BODY = 16 * 1024
MAX_JSON_DEPTH = 4

SMTP_HOST = os.environ.get("SMTP_HOST", "")
SMTP_PORT = _env_int("SMTP_PORT", 587)
SMTP_USER = os.environ.get("SMTP_USER", "")
SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "")
SMTP_STARTTLS = os.environ.get("SMTP_STARTTLS", "true").lower() == "true"
SMTP_SSL = os.environ.get("SMTP_SSL", "false").lower() == "true"
NOTIFY_FROM = os.environ.get("NOTIFY_FROM", "")
NOTIFY_TO = [a.strip() for a in os.environ.get("NOTIFY_TO", "").split(",") if a.strip()]

# RFC 5322 dot-atom local part (letters, digits, ! # $ % & ' * + / = ? ^ _ ` { | } ~ -) and an LDH domain.
# Keep in sync with EMAIL_RE in src/static/assets/js/main.js.
EMAIL_RE = re.compile(
    r"^[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+(?:\.[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+)*"
    r"@(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+(?:[A-Za-z]{2,63}|xn--[A-Za-z0-9-]{1,59})$")
INSECURE_SALTS = {"", "change-me", "changeme"}
COUNTRIES = {"IN", "US", "GB", "OTHER"}
INTERESTS = {"demo", "pilot", "creator", "starter", "pro", "enterprise", "checklist", "partner"}
# Lead magnet: "2026 Influencer Disclosure Checklist", one PDF per edition (files live in public/downloads/).
EDITIONS = {"in", "us", "uk"}
EDITION_COUNTRY = {"in": "IN", "us": "US", "uk": "GB"}
CHECKLIST_SLUG = {"in": "india", "us": "us", "uk": "uk"}
CHECKLIST_URL = "/downloads/caegis-influencer-disclosure-checklist-2026-{slug}.pdf"
CHECKLIST_THANKS = "/{edition}/checklist-thanks"
REGION_PREFIXES = {"in", "us", "uk"}
PLATFORMS = {"youtube", "instagram", "other"}
LIMITS = {"name": 120, "email": 254, "company": 160, "role": 120, "creators": 40, "message": 4000, "source_page": 200}
SCALAR_FIELDS = set(LIMITS) | {"country", "interest", "source", "edition", "website", "consent", "updates"}
MULTILINE_FIELDS = {"message"}
FIELDS = ["id", "created_at", "name", "email", "company", "role", "country", "creators", "platforms",
          "interest", "message", "updates_opt_in", "consent", "source_page", "ip_hash", "user_agent", "edition"]

_db_lock = threading.Lock()


# --------------------------------------------------------------------------- storage

def _db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def _check_config() -> None:
    if APP_ENV != "development" and IP_HASH_SALT.strip().lower() in INSECURE_SALTS:
        raise RuntimeError("IP_HASH_SALT is unset or a placeholder; set a random value "
                           "(openssl rand -hex 32) or APP_ENV=development for local use")
    if len(IP_HASH_SALT) < 16:
        log.warning("IP_HASH_SALT is shorter than 16 characters; use `openssl rand -hex 32` in production")


def _init_storage() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = _db()
    try:
        with conn:
            conn.execute("""CREATE TABLE IF NOT EXISTS leads (
                id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL,
                name TEXT NOT NULL, email TEXT NOT NULL, company TEXT NOT NULL, role TEXT, country TEXT NOT NULL,
                creators TEXT, platforms TEXT, interest TEXT, message TEXT, updates_opt_in INTEGER NOT NULL DEFAULT 0,
                consent INTEGER NOT NULL, source_page TEXT, ip_hash TEXT, user_agent TEXT, edition TEXT)""")
            cols = {r[1] for r in conn.execute("PRAGMA table_info(leads)")}
            if "edition" not in cols:  # databases created before the checklist lead magnet
                conn.execute("ALTER TABLE leads ADD COLUMN edition TEXT")
                log.info("migrated leads table: added edition column")
            # Older rows stored the full user-agent; keep only the coarse family the privacy policy describes.
            changed = 0
            for rid, ua in conn.execute("SELECT id, user_agent FROM leads WHERE user_agent IS NOT NULL").fetchall():
                fam = _ua_family(ua) if not _is_ua_family(ua) else ua
                if fam != ua:
                    conn.execute("UPDATE leads SET user_agent=? WHERE id=?", (fam, rid))
                    changed += 1
    finally:
        conn.close()
    _upgrade_csv()
    if changed:
        log.info("coarsened %s stored user-agents", changed)
        _rebuild_csv()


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


def _rebuild_csv() -> None:
    """Regenerate the CSV mirror from SQLite (the source of truth), e.g. after a retention purge."""
    conn = _db()
    try:
        conn.row_factory = sqlite3.Row
        rows = [dict(r) for r in conn.execute(f"SELECT {','.join(FIELDS)} FROM leads ORDER BY id")]
    finally:
        conn.close()
    tmp = CSV_PATH.with_suffix(".csv.tmp")
    with tmp.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({k: _csv_safe("" if r.get(k) is None else r.get(k)) for k in FIELDS})
    os.replace(tmp, CSV_PATH)


def _months_ago(now: datetime, months: int) -> datetime:
    y, m = divmod(now.year * 12 + (now.month - 1) - months, 12)
    m += 1
    days_in_month = [31, 29 if (y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)) else 28,
                     31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1]
    return now.replace(year=y, month=m, day=min(now.day, days_in_month))


def purge_expired(now: datetime | None = None) -> int:
    """Delete leads older than the retention periods from SQLite and the CSV mirror. Returns rows deleted."""
    now = now or datetime.now(timezone.utc)
    deleted = 0
    with _db_lock:
        conn = _db()
        try:
            conn.execute("PRAGMA secure_delete=ON")
            with conn:
                if CHECKLIST_RETENTION_MONTHS > 0:
                    cutoff = _months_ago(now, CHECKLIST_RETENTION_MONTHS).isoformat(timespec="seconds")
                    deleted += conn.execute("DELETE FROM leads WHERE interest='checklist' AND created_at < ?",
                                            (cutoff,)).rowcount
                if LEAD_RETENTION_MONTHS > 0:
                    cutoff = _months_ago(now, LEAD_RETENTION_MONTHS).isoformat(timespec="seconds")
                    deleted += conn.execute("DELETE FROM leads WHERE COALESCE(interest,'') <> 'checklist' "
                                            "AND created_at < ?", (cutoff,)).rowcount
        finally:
            conn.close()
        if deleted:
            _rebuild_csv()
    if deleted:
        log.info("retention purge removed %s lead(s)", deleted)
    return deleted


async def _purge_loop() -> None:
    while True:
        await asyncio.sleep(PURGE_INTERVAL_SECONDS)
        try:
            await run_in_threadpool(purge_expired)
        except Exception:  # noqa: BLE001 — keep the loop alive; try again next interval
            log.exception("retention purge failed")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    _check_config()
    _init_storage()
    purge_expired()
    task = asyncio.create_task(_purge_loop())
    log.info("lead-api ready; data=%s origins=%s smtp=%s retention=%sm/%sm", DATA_DIR, sorted(ALLOWED_ORIGINS),
             bool(SMTP_HOST and NOTIFY_TO), LEAD_RETENTION_MONTHS, CHECKLIST_RETENTION_MONTHS)
    try:
        yield
    finally:
        task.cancel()


app = FastAPI(title="Caegis lead API", docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)


# --------------------------------------------------------------------------- client identity + rate limit

def _parse_ip(value: str) -> ipaddress.IPv4Address | ipaddress.IPv6Address | None:
    try:
        return ipaddress.ip_address(value.strip())
    except ValueError:
        return None


def _trusted(addr: Any) -> bool:
    return addr is not None and any(addr in net for net in TRUSTED_PROXIES if addr.version == net.version)


_warned_untrusted_xff = False


def _client_ip(request: Request) -> str:
    """The visitor's IP: X-Forwarded-For is honoured only when the direct peer is a trusted proxy, and then the
    right-most address that is not itself a trusted proxy is used (left-most entries are client-controlled)."""
    global _warned_untrusted_xff
    peer = request.client.host if request.client else "unknown"
    if not (TRUST_PROXY and _trusted(_parse_ip(peer))):
        if TRUST_PROXY and request.headers.get("x-forwarded-for") and not _warned_untrusted_xff:
            _warned_untrusted_xff = True
            log.warning("ignoring X-Forwarded-For from untrusted peer %s; if this is your reverse proxy, add it "
                        "to TRUSTED_PROXIES or every visitor will share one rate-limit bucket", peer)
        return peer
    hops = [h.strip() for h in request.headers.get("x-forwarded-for", "").split(",") if h.strip()]
    for hop in reversed(hops):
        addr = _parse_ip(hop)
        if addr is None:
            return peer  # garbage in the chain: don't guess
        if not _trusted(addr):
            return str(addr)
    return str(_parse_ip(hops[0])) if hops else peer


def _rate_key(ip: str) -> str:
    """Rate-limit bucket: the full IPv4 address, or the /64 network for IPv6 (one subscriber's prefix)."""
    addr = _parse_ip(ip)
    if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped is None:
        return str(ipaddress.ip_network(f"{addr}/64", strict=False))
    if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped is not None:
        return str(addr.ipv4_mapped)
    return ip


class RateLimiter:
    """Sliding one-hour window per client with separate budgets for accepted and rejected submissions.
    Memory is bounded by evicting idle, unblocked clients first, so a flood of new keys cannot flush a blocked one."""

    WINDOW = 3600.0

    def __init__(self, accepted_limit: int, invalid_limit: int, max_keys: int = 10000):
        self.accepted_limit = accepted_limit
        self.invalid_limit = invalid_limit
        self.max_keys = max_keys
        self._hits: dict[str, dict[str, Any]] = {}
        self._lock = threading.Lock()

    def _prune(self, entry: dict[str, Any], now: float) -> None:
        for kind in ("ok", "bad"):
            q = entry[kind]
            while q and now - q[0] > self.WINDOW:
                q.popleft()

    def _is_blocked(self, entry: dict[str, Any]) -> bool:
        return len(entry["ok"]) >= self.accepted_limit or len(entry["bad"]) >= self.invalid_limit

    def blocked(self, key: str, now: float | None = None) -> bool:
        now = time.monotonic() if now is None else now
        with self._lock:
            entry = self._hits.get(key)
            if not entry:
                return False
            self._prune(entry, now)
            return self._is_blocked(entry)

    def record(self, key: str, accepted: bool, now: float | None = None) -> None:
        now = time.monotonic() if now is None else now
        with self._lock:
            entry = self._hits.setdefault(key, {"ok": deque(), "bad": deque(), "last": now})
            entry["ok" if accepted else "bad"].append(now)
            entry["last"] = now
            if len(self._hits) > self.max_keys:
                self._evict(now)

    def _evict(self, now: float) -> None:
        for k in list(self._hits):
            e = self._hits[k]
            self._prune(e, now)
            if not e["ok"] and not e["bad"]:
                del self._hits[k]
        if len(self._hits) <= self.max_keys:
            return
        target = int(self.max_keys * 0.8)
        idle = sorted((e["last"], k) for k, e in self._hits.items() if not self._is_blocked(e))
        for _, k in idle[: max(0, len(self._hits) - target)]:
            del self._hits[k]
        if len(self._hits) > self.max_keys * 5:  # hard cap, only reachable if almost every key is blocked
            for _, k in sorted((e["last"], k) for k, e in self._hits.items())[: len(self._hits) - self.max_keys]:
                del self._hits[k]


limiter = RateLimiter(RATE_LIMIT_PER_HOUR, INVALID_LIMIT_PER_HOUR)


def _origin_ok(request: Request) -> bool:
    origin = request.headers.get("origin") or ""
    if not origin:
        ref = request.headers.get("referer") or ""
        if ref:
            p = urlparse(ref)
            origin = f"{p.scheme}://{p.netloc}"
    # Browsers always send Origin on cross-site POSTs; reject mismatches. Allow missing (curl/no-JS edge cases).
    return not origin or origin.rstrip("/") in ALLOWED_ORIGINS


# --------------------------------------------------------------------------- input handling

class BadRequest(ValueError):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


def _clean(value: Any, limit: int, multiline: bool = False) -> str:
    s = "" if value is None else str(value)
    s = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", s)
    if multiline:
        s = s.replace("\r\n", "\n").replace("\r", "\n")
    else:
        s = re.sub(r"[\t\r\n  \x85]+", " ", s)  # single-line: never let CR/LF reach a header or CSV row
    return s.strip()[:limit]


def _csv_safe(v: Any) -> Any:
    # Neutralise spreadsheet formula injection in the CSV mirror.
    if isinstance(v, str) and v[:1] in ("=", "+", "-", "@", "\t", "\r", "|", "%"):
        return "'" + v
    return v


def _depth(v: Any, level: int = 0) -> int:
    if level > MAX_JSON_DEPTH:
        return level
    if isinstance(v, dict):
        return max([_depth(x, level + 1) for x in v.values()], default=level + 1)
    if isinstance(v, list):
        return max([_depth(x, level + 1) for x in v], default=level + 1)
    return level


def _validate_types(data: dict[str, Any]) -> list[str]:
    """Fields must be scalars (str/bool/number); platforms a string or a list of strings."""
    bad = []
    for k in SCALAR_FIELDS:
        v = data.get(k)
        if v is not None and not isinstance(v, (str, bool, int, float)):
            bad.append(k)
    p = data.get("platforms")
    if p is not None and not isinstance(p, str) and not (isinstance(p, list) and all(isinstance(x, str) for x in p)):
        bad.append("platforms")
    return sorted(bad)


async def _payload(request: Request) -> tuple[dict[str, Any], bool]:
    ctype = request.headers.get("content-type", "")
    declared = request.headers.get("content-length", "")
    if declared.isdigit() and int(declared) > MAX_BODY:
        raise BadRequest("Request too large.", 413)
    body = b""
    async for chunk in request.stream():
        body += chunk
        if len(body) > MAX_BODY:
            raise BadRequest("Request too large.", 413)
    if "application/json" in ctype:
        try:
            data = json.loads(body or b"{}")
        except (ValueError, RecursionError):
            raise BadRequest("Invalid request.") from None
        if not isinstance(data, dict):
            raise BadRequest("Invalid request.")
        if _depth(data) > MAX_JSON_DEPTH:
            raise BadRequest("Invalid request.")
        return data, True
    request._body = body  # let Starlette parse the form from the bytes we already read
    try:
        form: FormData = await request.form()
    except Exception:  # noqa: BLE001 — malformed multipart / urlencoded
        raise BadRequest("Invalid request.") from None
    data: dict[str, Any] = {}
    for k, v in form.multi_items():
        if isinstance(v, UploadFile):
            raise BadRequest("Invalid request.")
        if k != "platforms":
            data[k] = v
    data["platforms"] = [v for v in form.getlist("platforms") if isinstance(v, str)]
    return data, False


def _wants_json(request: Request) -> bool:
    return ("application/json" in request.headers.get("content-type", "")
            or "application/json" in request.headers.get("accept", ""))


def _region_prefix(source_page: str) -> str:
    """'/in/demo?src=x' -> '/in'; anything else -> '' (x-default)."""
    first = urlparse(source_page or "").path.strip("/").split("/")[0].lower()
    return f"/{first}" if first in REGION_PREFIXES else ""


def _reply(is_json: bool, status: int, error: str | None = None, extra: dict[str, Any] | None = None,
           redirect: str | None = None, error_page: str | None = None):
    if is_json:
        body = {"ok": error is None, **({"error": error} if error else {}), **(extra or {})}
        return JSONResponse(body, status_code=status)
    if error is None:
        return RedirectResponse(redirect or THANKS_URL, status_code=303)
    # No-JS form post: send people to a readable page instead of raw JSON.
    return RedirectResponse(error_page or FORM_ERROR_URL, status_code=303)


def _error_page(prefix: str, reason: str, fields: list[str] | None = None) -> str:
    q = f"reason={quote(reason)}" + (f"&fields={quote(','.join(fields))}" if fields else "")
    return f"{prefix}{FORM_ERROR_URL}?{q}"


_UA_BOT = re.compile(r"bot|crawl|spider|slurp|curl|wget|python|httpx|go-http|headless|java/|okhttp|libwww", re.I)


def _is_ua_family(ua: str) -> bool:
    return ua in ("", "bot/other") or bool(re.fullmatch(r"[A-Za-z ]+ on [A-Za-z ]+", ua or ""))


def _ua_family(ua: str) -> str:
    """Coarse browser/OS family, e.g. 'Chrome on Windows'. The full user-agent string is never stored."""
    u = (ua or "").lower()
    if not u:
        return ""
    if _UA_BOT.search(u):
        return "bot/other"
    if "edg/" in u or "edga/" in u or "edgios/" in u:
        browser = "Edge"
    elif "opr/" in u or "opera" in u:
        browser = "Opera"
    elif "samsungbrowser" in u:
        browser = "Samsung Internet"
    elif "firefox/" in u or "fxios/" in u:
        browser = "Firefox"
    elif "chrome/" in u or "crios/" in u or "chromium/" in u:
        browser = "Chrome"
    elif "safari/" in u:
        browser = "Safari"
    else:
        browser = "Other"
    if "android" in u:
        osname = "Android"
    elif "iphone" in u or "ipad" in u or "ipod" in u:
        osname = "iOS"
    elif "windows" in u:
        osname = "Windows"
    elif "cros" in u:
        osname = "ChromeOS"
    elif "mac os x" in u or "macintosh" in u:
        osname = "macOS"
    elif "linux" in u:
        osname = "Linux"
    else:
        osname = "Other"
    return f"{browser} on {osname}"


def _ip_hash(ip: str) -> str:
    return hmac.new(IP_HASH_SALT.encode(), ip.encode(), hashlib.sha256).hexdigest()[:16]


# --------------------------------------------------------------------------- notification

def _header_safe(v: Any, limit: int = 200) -> str:
    return re.sub(r"[\x00-\x1f\x7f  \x85]+", " ", str(v or "")).strip()[:limit]


def _notify(lead: dict[str, Any]) -> None:
    """Email the team about a stored lead. Never raises: the lead is already stored."""
    if not (SMTP_HOST and NOTIFY_TO and NOTIFY_FROM):
        return
    try:
        msg = EmailMessage()
        if lead.get("interest") == "checklist":
            subject = (f"[Caegis] Checklist download ({str(lead.get('edition') or '').upper()} edition) — "
                       f"{lead.get('company') or lead.get('email')}")
        elif lead.get("interest") == "partner":
            subject = (f"[Caegis] Partner application — {lead.get('company')} ({lead.get('country')}, "
                       f"{lead.get('role') or 'role not given'})")
        else:
            subject = (f"[Caegis] New {lead.get('interest') or 'demo'} request — "
                       f"{lead.get('company')} ({lead.get('country')})")
        msg["Subject"] = _header_safe(subject)
        msg["From"] = NOTIFY_FROM
        msg["To"] = ", ".join(NOTIFY_TO)
        reply_to = _header_safe(lead.get("email"), 254)
        if EMAIL_RE.match(reply_to):
            msg["Reply-To"] = reply_to
        msg.set_content("\n".join(f"{k}: {lead.get(k, '')}" for k in FIELDS if k not in ("ip_hash",)))
        if SMTP_SSL:
            s = smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=15)
        else:
            s = smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=15)
        with s:
            if not SMTP_SSL and SMTP_STARTTLS:
                s.starttls()
            if SMTP_USER:
                s.login(SMTP_USER, SMTP_PASSWORD)
            s.send_message(msg)
        log.info("notification sent for lead %s", lead.get("id"))
    except Exception:  # noqa: BLE001 — the lead is already stored; never fail the request on email
        log.exception("notification email failed for lead %s", lead.get("id"))


# --------------------------------------------------------------------------- geo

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


# --------------------------------------------------------------------------- routes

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
    is_json = _wants_json(request)
    if not _origin_ok(request):
        return JSONResponse({"ok": False, "error": "Forbidden origin."}, status_code=403)
    ip = _client_ip(request)
    key = _rate_key(ip)
    prefix = _region_prefix(request.headers.get("referer", ""))  # refined from source_page once the body is read
    if limiter.blocked(key):
        return _reply(is_json, 429, "Too many requests. Please try again later.",
                      error_page=_error_page(prefix, "rate"))
    try:
        data, _ = await _payload(request)
        bad_types = _validate_types(data)
    except BadRequest as e:
        limiter.record(key, accepted=False)
        return _reply(is_json, e.status, str(e), error_page=_error_page(prefix, "invalid"))
    if "source_page" not in bad_types and data.get("source_page"):
        prefix = _region_prefix(_clean(data.get("source_page"), LIMITS["source_page"]))
    if bad_types:
        limiter.record(key, accepted=False)
        return _reply(is_json, 422, "Please check: " + ", ".join(bad_types) + ".",
                      error_page=_error_page(prefix, "invalid", bad_types))

    interest = _clean(data.get("interest"), 20).lower() or "demo"
    if _clean(data.get("source"), 20).lower() == "checklist":
        interest = "checklist"
    is_checklist = interest == "checklist"
    edition = _clean(data.get("edition"), 5).lower()

    if _clean(data.get("website"), 200):  # honeypot: pretend success, store nothing
        log.info("honeypot hit from %s", _ip_hash(ip))
        limiter.record(key, accepted=True)
        if is_checklist and edition in EDITIONS:
            return _reply(is_json, 200, extra={"download": CHECKLIST_URL.format(slug=CHECKLIST_SLUG[edition])},
                          redirect=CHECKLIST_THANKS.format(edition=edition))
        return _reply(is_json, 200, redirect=f"{prefix}{THANKS_URL}")

    lead = {k: _clean(data.get(k), n, multiline=k in MULTILINE_FIELDS) for k, n in LIMITS.items()}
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
    local = lead["email"].rsplit("@", 1)[0]
    if not EMAIL_RE.match(lead["email"]) or len(local) > 64:
        errors.append("email")
    if country not in COUNTRIES:
        errors.append("country")
    if interest not in INTERESTS:
        interest = "demo"
    if not consent:
        errors.append("consent")
    if errors:
        limiter.record(key, accepted=False)
        return _reply(is_json, 422, "Please check: " + ", ".join(errors) + ".",
                      error_page=_error_page(prefix, "invalid", errors))

    row = {
        **lead, "country": country, "interest": interest, "platforms": ",".join(platforms),
        "updates_opt_in": int(updates), "consent": 1, "ip_hash": _ip_hash(ip),
        "user_agent": _ua_family(request.headers.get("user-agent", "")), "edition": edition or None,
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    cols = [c for c in FIELDS if c != "id"]

    def store() -> None:
        with _db_lock:
            conn = _db()
            try:
                with conn:
                    cur = conn.execute(f"INSERT INTO leads ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})",
                                       [row[c] for c in cols])
                    row["id"] = cur.lastrowid
            finally:
                conn.close()
            try:
                new_file = not CSV_PATH.exists()
                with CSV_PATH.open("a", newline="", encoding="utf-8") as f:
                    w = csv.DictWriter(f, fieldnames=FIELDS)
                    if new_file:
                        w.writeheader()
                    w.writerow({k: _csv_safe("" if row.get(k) is None else row.get(k)) for k in FIELDS})
            except OSError:  # the SQLite row is the record; the mirror is rebuilt on the next purge
                log.exception("CSV mirror write failed for lead %s", row["id"])

    await run_in_threadpool(store)
    limiter.record(key, accepted=True)
    log.info("lead %s stored (%s, %s%s)", row["id"], country, interest, f", {edition}" if edition else "")
    threading.Thread(target=_notify, args=(row,), daemon=True).start()
    if is_checklist:
        return _reply(is_json, 200, extra={"download": CHECKLIST_URL.format(slug=CHECKLIST_SLUG[edition]),
                                           "edition": edition},
                      redirect=CHECKLIST_THANKS.format(edition=edition))
    return _reply(is_json, 200, redirect=f"{prefix}{THANKS_URL}")
