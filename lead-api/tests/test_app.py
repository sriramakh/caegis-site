"""Tests for the lead API (demo form + checklist lead magnet).

Run:  python -m pytest lead-api/tests -q      (deps: lead-api/requirements-dev.txt)
"""
from __future__ import annotations

import csv
import gzip
import importlib
import shutil
import sqlite3
import sys
import threading
from datetime import datetime, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

API_DIR = Path(__file__).resolve().parent.parent
ORIGIN = "https://caegis.club"
H = {"Origin": ORIGIN}
DEMO = {"name": "Ann Lee", "email": "a@agency.example", "company": "Acme Agency", "country": "US", "consent": "yes"}


def load_app(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, **env: str):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("GEO_DB", str(tmp_path / "missing.mmdb"))
    monkeypatch.setenv("RATE_LIMIT_PER_HOUR", "1000")
    monkeypatch.setenv("IP_HASH_SALT", "test-salt-0123456789abcdef")
    monkeypatch.delenv("APP_ENV", raising=False)
    for k in ("SMTP_HOST", "NOTIFY_FROM", "NOTIFY_TO", "TRUSTED_PROXIES", "INVALID_LIMIT_PER_HOUR"):
        monkeypatch.delenv(k, raising=False)
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    sys.path.insert(0, str(API_DIR))
    sys.modules.pop("app", None)
    module = importlib.import_module("app")
    sys.path.remove(str(API_DIR))
    return module


@pytest.fixture()
def api(tmp_path, monkeypatch):
    module = load_app(tmp_path, monkeypatch)
    with TestClient(module.app) as client:
        yield module, client, tmp_path


def rows(tmp_path: Path):
    conn = sqlite3.connect(tmp_path / "leads.sqlite3")
    conn.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in conn.execute("select * from leads order by id")]
    finally:
        conn.close()


def csv_rows(tmp_path: Path):
    with (tmp_path / "leads.csv").open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


# --------------------------------------------------------------------------- core behaviour

def test_demo_lead_still_requires_name_and_company(api):
    _, client, tmp = api
    r = client.post("/api/lead", json={"email": "a@agency.example", "country": "US", "consent": "yes"}, headers=H)
    assert r.status_code == 422
    assert "name" in r.json()["error"] and "company" in r.json()["error"]
    r = client.post("/api/lead", json={**DEMO, "interest": "pilot"}, headers=H)
    assert r.status_code == 200 and r.json() == {"ok": True}
    (row,) = rows(tmp)
    assert row["interest"] == "pilot" and row["edition"] is None


def test_partner_application_is_stored_as_partner(api):
    _, client, tmp = api
    r = client.post("/api/lead", json={**DEMO, "interest": "partner", "role": "Creator coach or educator",
                                       "creators": "51–200", "message": "I run a course for 300 creators."}, headers=H)
    assert r.status_code == 200 and r.json() == {"ok": True}
    (row,) = rows(tmp)
    assert row["interest"] == "partner" and row["role"] == "Creator coach or educator"
    assert row["creators"] == "51–200"


@pytest.mark.parametrize("edition,country,slug", [("in", "IN", "india"), ("us", "US", "us"), ("uk", "GB", "uk")])
def test_checklist_lead_minimal_fields(api, edition, country, slug):
    _, client, tmp = api
    r = client.post("/api/lead", json={"email": "Lead@Agency.example", "edition": edition, "interest": "checklist",
                                       "consent": "yes", "source_page": f"/{edition}/checklist"}, headers=H)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["ok"] is True and body["edition"] == edition
    assert body["download"] == f"/downloads/caegis-influencer-disclosure-checklist-2026-{slug}.pdf"
    (row,) = rows(tmp)
    assert row["email"] == "lead@agency.example"
    assert row["interest"] == "checklist" and row["edition"] == edition and row["country"] == country
    assert row["name"] == "" and row["company"] == ""
    data = csv_rows(tmp)
    assert data[0]["edition"] == edition and data[0]["interest"] == "checklist"


def test_checklist_source_alias_and_explicit_country(api):
    _, client, tmp = api
    r = client.post("/api/lead", json={"email": "x@brand.example", "edition": "uk", "source": "checklist",
                                       "country": "OTHER", "consent": "on", "name": "Sam", "company": "Brand Co"},
                    headers=H)
    assert r.status_code == 200
    (row,) = rows(tmp)
    assert row["interest"] == "checklist" and row["country"] == "OTHER" and row["company"] == "Brand Co"


@pytest.mark.parametrize("payload,missing", [
    ({"email": "x@brand.example", "interest": "checklist", "consent": "yes"}, "edition"),
    ({"email": "x@brand.example", "interest": "checklist", "edition": "fr", "consent": "yes"}, "edition"),
    ({"email": "not-an-email", "interest": "checklist", "edition": "us", "consent": "yes"}, "email"),
    ({"email": "x@brand.example", "interest": "checklist", "edition": "us"}, "consent"),
])
def test_checklist_validation(api, payload, missing):
    _, client, tmp = api
    r = client.post("/api/lead", json=payload, headers=H)
    assert r.status_code == 422 and missing in r.json()["error"]
    assert rows(tmp) == []


@pytest.mark.parametrize("email", ["o'brien@agency.example", "first.last+pilot@agency.co.uk", "a_b-c@sub.agency.io",
                                   "x@xn--bcher-kva.example"])
def test_email_accepts_rfc_local_parts(api, email):
    _, client, tmp = api
    r = client.post("/api/lead", json={**DEMO, "email": email}, headers=H)
    assert r.status_code == 200, r.text
    assert rows(tmp)[0]["email"] == email.lower()


@pytest.mark.parametrize("email", ["a@b", "a b@agency.example", "a@@agency.example", ".a@agency.example",
                                   "a..b@agency.example", "a@agency..example", "a<b>@agency.example",
                                   "x" * 65 + "@agency.example"])
def test_email_rejects_invalid(api, email):
    _, client, _ = api
    r = client.post("/api/lead", json={**DEMO, "email": email}, headers=H)
    assert r.status_code == 422 and "email" in r.json()["error"]


def test_checklist_form_post_redirects_to_regional_thanks(api):
    _, client, tmp = api
    r = client.post("/api/lead", data={"email": "f@agency.example", "edition": "in", "interest": "checklist",
                                       "consent": "yes"}, headers=H, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/in/checklist-thanks"
    assert rows(tmp)[0]["edition"] == "in"


def test_demo_form_post_redirects_to_regional_thanks_and_error_page(api):
    _, client, tmp = api
    form = {**DEMO, "source_page": "/uk/demo", "platforms": ["youtube", "instagram"]}
    r = client.post("/api/lead", data=form, headers=H, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/uk/thanks"
    assert rows(tmp)[0]["platforms"] == "instagram,youtube"
    r = client.post("/api/lead", data={**form, "email": "nope"}, headers=H, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/uk/form-error?reason=invalid&fields=email"
    r = client.post("/api/lead", data={"email": "x"}, headers={**H, "Referer": "https://caegis.club/in/demo"},
                    follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"].startswith("/in/form-error?reason=invalid")


def test_honeypot_stores_nothing(api):
    _, client, tmp = api
    r = client.post("/api/lead", json={"email": "bot@spam.example", "edition": "us", "interest": "checklist",
                                       "consent": "yes", "website": "http://spam"}, headers=H)
    assert r.status_code == 200 and "download" in r.json()
    assert rows(tmp) == []


def test_foreign_origin_rejected(api):
    _, client, _ = api
    r = client.post("/api/lead", json={"email": "x@brand.example", "edition": "us", "interest": "checklist",
                                       "consent": "yes"}, headers={"Origin": "https://evil.example"})
    assert r.status_code == 403


def test_migrates_existing_database_and_csv(tmp_path, monkeypatch):
    old_fields = ["id", "created_at", "name", "email", "company", "role", "country", "creators", "platforms",
                  "interest", "message", "updates_opt_in", "consent", "source_page", "ip_hash", "user_agent"]
    recent = datetime.now(timezone.utc).isoformat(timespec="seconds")
    conn = sqlite3.connect(tmp_path / "leads.sqlite3")
    conn.execute("""CREATE TABLE leads (
        id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL,
        name TEXT NOT NULL, email TEXT NOT NULL, company TEXT NOT NULL, role TEXT, country TEXT NOT NULL,
        creators TEXT, platforms TEXT, interest TEXT, message TEXT, updates_opt_in INTEGER NOT NULL DEFAULT 0,
        consent INTEGER NOT NULL, source_page TEXT, ip_hash TEXT, user_agent TEXT)""")
    conn.execute("INSERT INTO leads (created_at,name,email,company,country,interest,consent,user_agent) "
                 "VALUES (?,'Old Lead','old@a.example','Old Co','IN','demo',1,"
                 "'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36')",
                 (recent,))
    conn.commit()
    conn.close()
    with (tmp_path / "leads.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=old_fields)
        w.writeheader()
        w.writerow({"id": 1, "created_at": recent, "name": "Old Lead", "email": "old@a.example",
                    "company": "Old Co", "country": "IN"})

    module = load_app(tmp_path, monkeypatch)
    with TestClient(module.app) as client:
        r = client.post("/api/lead", json={"email": "new@a.example", "edition": "us", "interest": "checklist",
                                           "consent": "yes"}, headers=H)
        assert r.status_code == 200
    got = rows(tmp_path)
    assert [g["email"] for g in got] == ["old@a.example", "new@a.example"]
    assert got[0]["edition"] is None and got[1]["edition"] == "us"
    assert got[0]["user_agent"] == "Chrome on Windows"  # full user-agent coarsened on startup
    with (tmp_path / "leads.csv").open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        assert reader.fieldnames == module.FIELDS
        data = list(reader)
    assert [d["email"] for d in data] == ["old@a.example", "new@a.example"]
    assert data[0]["name"] == "Old Lead" and data[1]["edition"] == "us"
    assert "Mozilla" not in (tmp_path / "leads.csv").read_text(encoding="utf-8")


# --------------------------------------------------------------------------- privacy

def test_user_agent_and_ip_are_minimised(api):
    module, client, tmp = api
    ua = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Version/18.0 Mobile Safari/604.1"
    r = client.post("/api/lead", json=DEMO, headers={**H, "User-Agent": ua})
    assert r.status_code == 200
    (row,) = rows(tmp)
    assert row["user_agent"] == "Safari on iOS"
    assert row["ip_hash"] == module._ip_hash("testclient") and len(row["ip_hash"]) == 16
    assert "iPhone OS" not in (tmp / "leads.csv").read_text(encoding="utf-8")


@pytest.mark.parametrize("salt", ["", "change-me"])
def test_refuses_to_start_with_placeholder_salt(tmp_path, monkeypatch, salt):
    module = load_app(tmp_path, monkeypatch, IP_HASH_SALT=salt)
    with pytest.raises(RuntimeError, match="IP_HASH_SALT"):
        with TestClient(module.app):
            pass


def test_development_mode_allows_placeholder_salt(tmp_path, monkeypatch):
    module = load_app(tmp_path, monkeypatch, IP_HASH_SALT="", APP_ENV="development")
    with TestClient(module.app) as client:
        assert client.get("/api/health").json() == {"ok": True}


def test_retention_purge_deletes_expired_rows_from_db_and_csv(api):
    module, client, tmp = api
    for email, interest, edition in (("old-demo@a.example", "demo", None), ("old-list@a.example", "checklist", "us"),
                                     ("mid-demo@a.example", "demo", None), ("mid-list@a.example", "checklist", "uk")):
        r = client.post("/api/lead", json={**DEMO, "email": email, "interest": interest,
                                           **({"edition": edition} if edition else {})}, headers=H)
        assert r.status_code == 200
    conn = sqlite3.connect(tmp / "leads.sqlite3")
    with conn:  # backdate: 25 months for the "old" pair, 13 months for the "mid" pair
        conn.execute("UPDATE leads SET created_at='2024-01-10T00:00:00+00:00' WHERE email LIKE 'old-%'")
        conn.execute("UPDATE leads SET created_at='2025-01-10T00:00:00+00:00' WHERE email LIKE 'mid-%'")
    conn.close()
    deleted = module.purge_expired(now=datetime(2026, 2, 15, tzinfo=timezone.utc))
    assert deleted == 3  # both "old" rows (24m / 12m) and the 13-month-old checklist row
    assert [r["email"] for r in rows(tmp)] == ["mid-demo@a.example"]
    assert [r["email"] for r in csv_rows(tmp)] == ["mid-demo@a.example"]


def test_months_ago_handles_month_ends():
    from importlib import import_module
    sys.path.insert(0, str(API_DIR))
    try:
        mod = import_module("app")
    finally:
        sys.path.remove(str(API_DIR))
    assert mod._months_ago(datetime(2026, 3, 31, tzinfo=timezone.utc), 1).day == 28
    assert mod._months_ago(datetime(2026, 1, 15, tzinfo=timezone.utc), 12).year == 2025


# --------------------------------------------------------------------------- CSV + notification

def test_csv_formula_injection_is_neutralised(api):
    _, client, tmp = api
    r = client.post("/api/lead", json={**DEMO, "name": '=HYPERLINK("http://e","x")', "company": "+1+1",
                                       "role": "@SUM(A1)", "message": "-2+3", "creators": "|cmd"}, headers=H)
    assert r.status_code == 200
    (row,) = csv_rows(tmp)
    assert row["name"].startswith("'=") and row["company"] == "'+1+1" and row["role"] == "'@SUM(A1)"
    assert row["message"] == "'-2+3" and row["creators"] == "'|cmd"
    assert rows(tmp)[0]["name"] == '=HYPERLINK("http://e","x")'  # SQLite keeps the original


def test_crlf_is_stripped_from_single_line_fields(api):
    _, client, tmp = api
    r = client.post("/api/lead", json={**DEMO, "company": "Acme\r\nBcc: x@evil.example", "message": "line1\nline2"},
                    headers=H)
    assert r.status_code == 200
    (row,) = rows(tmp)
    assert row["company"] == "Acme Bcc: x@evil.example" and row["message"] == "line1\nline2"


class FakeSMTP:
    sent: list = []

    def __init__(self, *a, **k):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def starttls(self):
        pass

    def login(self, *a):
        pass

    def send_message(self, msg):
        FakeSMTP.sent.append(msg)


def test_notification_headers_are_single_line(tmp_path, monkeypatch):
    module = load_app(tmp_path, monkeypatch, SMTP_HOST="smtp.example", NOTIFY_FROM="n@caegis.example",
                      NOTIFY_TO="team@caegis.example")
    FakeSMTP.sent = []
    monkeypatch.setattr(module.smtplib, "SMTP", FakeSMTP)
    module._notify({"id": 1, "interest": "demo", "company": "Acme\r\nBcc: x@evil.example", "country": "US",
                    "email": "a@agency.example"})
    (msg,) = FakeSMTP.sent
    assert "\n" not in msg["Subject"] and "\r" not in msg["Subject"] and msg["Bcc"] is None
    assert msg["Reply-To"] == "a@agency.example"


def test_notification_failure_never_breaks_request_or_thread(tmp_path, monkeypatch):
    module = load_app(tmp_path, monkeypatch, SMTP_HOST="smtp.example", NOTIFY_FROM="n@caegis.example",
                      NOTIFY_TO="team@caegis.example")

    def boom(*a, **k):
        raise OSError("smtp down")

    monkeypatch.setattr(module.smtplib, "SMTP", boom)
    errors = []
    monkeypatch.setattr(threading, "excepthook", lambda a: errors.append(a.exc_value))
    module._notify({"id": 1})  # missing keys + failing SMTP: logged, not raised
    with TestClient(module.app) as client:
        r = client.post("/api/lead", json=DEMO, headers=H)
        assert r.status_code == 200
    for t in threading.enumerate():
        if t is not threading.current_thread() and t.daemon and t.name.startswith("Thread"):
            t.join(timeout=2)
    assert errors == [] and len(rows(tmp_path)) == 1


# --------------------------------------------------------------------------- input robustness

@pytest.mark.parametrize("payload", [
    {**DEMO, "platforms": 5}, {**DEMO, "platforms": [1, 2]}, {**DEMO, "name": {"a": 1}},
    {**DEMO, "consent": ["yes"]}, {**DEMO, "email": None, "company": ["x"]},
])
def test_wrong_json_types_are_422(api, payload):
    _, client, tmp = api
    r = client.post("/api/lead", json=payload, headers=H)
    assert r.status_code == 422, r.text
    assert rows(tmp) == []


@pytest.mark.parametrize("body", [b"[" * 5000, b'{"name": ' + b"[" * 50 + b"]" * 50 + b"}", b"[1]", b"{bad json"])
def test_malformed_or_deep_json_is_400(api, body):
    _, client, _ = api
    r = client.post("/api/lead", content=body, headers={**H, "Content-Type": "application/json"})
    assert r.status_code == 400


def test_oversized_body_is_413(api):
    _, client, tmp = api
    r = client.post("/api/lead", json={**DEMO, "message": "x" * 20000}, headers=H)
    assert r.status_code == 413
    assert rows(tmp) == []


# --------------------------------------------------------------------------- rate limiting

def test_validation_errors_do_not_lock_out_a_real_lead(tmp_path, monkeypatch):
    module = load_app(tmp_path, monkeypatch, RATE_LIMIT_PER_HOUR="2", INVALID_LIMIT_PER_HOUR="10")
    with TestClient(module.app) as client:
        for _ in range(5):
            assert client.post("/api/lead", json={"email": "bad"}, headers=H).status_code == 422
        assert client.post("/api/lead", json=DEMO, headers=H).status_code == 200
        assert client.post("/api/lead", json=DEMO, headers=H).status_code == 200
        r = client.post("/api/lead", json=DEMO, headers=H)
        assert r.status_code == 429  # accepted budget (2/h) used up
        r = client.post("/api/lead", data=DEMO, headers={**H, "Referer": "https://caegis.club/uk/demo"},
                        follow_redirects=False)
        assert r.status_code == 303 and r.headers["location"] == "/uk/form-error?reason=rate"


def test_invalid_flood_is_limited(tmp_path, monkeypatch):
    module = load_app(tmp_path, monkeypatch, INVALID_LIMIT_PER_HOUR="3")
    with TestClient(module.app) as client:
        codes = [client.post("/api/lead", json={"email": "bad"}, headers=H).status_code for _ in range(4)]
    assert codes == [422, 422, 422, 429]


def test_limiter_window_and_eviction_keep_blocked_keys(api):
    module, _, _ = api
    lim = module.RateLimiter(accepted_limit=2, invalid_limit=5, max_keys=10)
    lim.record("blocked", True, now=0.0)
    lim.record("blocked", True, now=1.0)
    assert lim.blocked("blocked", now=2.0)
    for i in range(50):  # flood of new keys must not flush the blocked one
        lim.record(f"k{i}", False, now=10.0 + i)
    assert lim.blocked("blocked", now=100.0)
    assert len(lim._hits) <= 10
    assert not lim.blocked("blocked", now=3700.0)  # window expires


def test_rate_key_buckets_ipv6_by_64(api):
    module, _, _ = api
    assert module._rate_key("2001:db8:1:2:aaaa::1") == module._rate_key("2001:db8:1:2:ffff::9") == "2001:db8:1:2::/64"
    assert module._rate_key("2001:db8:1:3::1") != module._rate_key("2001:db8:1:2::1")
    assert module._rate_key("::ffff:203.0.113.9") == "203.0.113.9"
    assert module._rate_key("203.0.113.9") == "203.0.113.9"


# --------------------------------------------------------------------------- X-Forwarded-For + geo

def _whoami(module, peer: str, xff: str | None):
    seen = {}

    def fake_geo(ip):
        seen["ip"] = ip
        return None, None

    module._geo_lookup = fake_geo
    with TestClient(module.app, client=(peer, 40000)) as client:
        client.get("/api/geo", headers={"X-Forwarded-For": xff} if xff else {})
    return seen["ip"]


def test_xff_trusted_only_from_configured_proxies(tmp_path, monkeypatch):
    module = load_app(tmp_path, monkeypatch, TRUSTED_PROXIES="127.0.0.1/32,172.16.0.0/12")
    assert _whoami(module, "127.0.0.1", "203.0.113.5") == "203.0.113.5"
    assert _whoami(module, "172.18.0.1", "203.0.113.5") == "203.0.113.5"
    # client-supplied left-most entry is ignored: the right-most untrusted hop wins
    assert _whoami(module, "127.0.0.1", "1.2.3.4, 203.0.113.5") == "203.0.113.5"
    assert _whoami(module, "127.0.0.1", "203.0.113.5, 172.18.0.2") == "203.0.113.5"
    # untrusted peer: header ignored entirely
    assert _whoami(module, "198.51.100.7", "1.2.3.4") == "198.51.100.7"
    # garbage in the chain falls back to the peer
    assert _whoami(module, "127.0.0.1", "not-an-ip") == "127.0.0.1"
    assert _whoami(module, "127.0.0.1", None) == "127.0.0.1"


def test_spoofed_xff_cannot_dodge_rate_limit(tmp_path, monkeypatch):
    module = load_app(tmp_path, monkeypatch, RATE_LIMIT_PER_HOUR="1", TRUSTED_PROXIES="127.0.0.1/32")
    with TestClient(module.app, client=("127.0.0.1", 1)) as client:
        assert client.post("/api/lead", json=DEMO, headers={**H, "X-Forwarded-For": "9.9.9.9, 203.0.113.5"}
                           ).status_code == 200
        r = client.post("/api/lead", json=DEMO, headers={**H, "X-Forwarded-For": "8.8.8.8, 203.0.113.5"})
        assert r.status_code == 429


class FakeReader:
    def get(self, ip):
        return {"49.36.0.10": {"country": {"iso_code": "IN"}}, "81.2.69.160": {"country": {"iso_code": "GB"}},
                "1.120.0.1": {"country_code": "AU"}}.get(ip)


def test_geo_lookup_maps_countries_to_regions(tmp_path, monkeypatch):
    module = load_app(tmp_path, monkeypatch)
    (tmp_path / "missing.mmdb").write_bytes(b"x" * 10)  # GEO_DB must exist
    module._geo_reader = FakeReader()
    assert module._geo_lookup("49.36.0.10") == ("IN", "in")
    assert module._geo_lookup("81.2.69.160") == ("GB", "uk")
    assert module._geo_lookup("1.120.0.1") == ("AU", None)
    assert module._geo_lookup("9.9.9.9") == (None, None)
    assert module._geo_lookup("10.0.0.1") == (None, None)  # private: never looked up
    assert module._geo_lookup("203.0.113.10") == (None, None)  # documentation range: not global
    assert module._geo_lookup("garbage") == (None, None)
    with TestClient(module.app, client=("81.2.69.160", 1)) as client:
        r = client.get("/api/geo")
    assert r.json() == {"country": "GB", "region": "uk", "source": "ip"}
    assert r.headers["cache-control"] == "private, max-age=300"


def test_geo_lookup_with_bundled_database(tmp_path, monkeypatch):
    pytest.importorskip("maxminddb")
    gz = API_DIR / "geo" / "dbip-country-lite.mmdb.gz"
    db = tmp_path / "geo.mmdb"
    with gzip.open(gz, "rb") as src, db.open("wb") as dst:
        shutil.copyfileobj(src, dst)
    module = load_app(tmp_path, monkeypatch, GEO_DB=str(db))
    country, region = module._geo_lookup("8.8.8.8")
    assert country == "US" and region == "us"
