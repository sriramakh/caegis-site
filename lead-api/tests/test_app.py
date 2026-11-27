"""Tests for the lead API (demo form + checklist lead magnet).

Run:  .venv-lead/bin/python -m pytest lead-api/tests -q
"""
from __future__ import annotations

import csv
import importlib
import sqlite3
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

API_DIR = Path(__file__).resolve().parent.parent
ORIGIN = "https://caegis.club"


def load_app(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("GEO_DB", str(tmp_path / "missing.mmdb"))
    monkeypatch.setenv("RATE_LIMIT_PER_HOUR", "1000")
    monkeypatch.setenv("IP_HASH_SALT", "test")
    monkeypatch.delenv("SMTP_HOST", raising=False)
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
    return [dict(r) for r in conn.execute("select * from leads order by id")]


def test_demo_lead_still_requires_name_and_company(api):
    _, client, tmp = api
    r = client.post("/api/lead", json={"email": "a@agency.example", "country": "US", "consent": "yes"},
                    headers={"Origin": ORIGIN})
    assert r.status_code == 422
    assert "name" in r.json()["error"] and "company" in r.json()["error"]
    r = client.post("/api/lead", json={"name": "Ann Lee", "email": "a@agency.example", "company": "Acme Agency",
                                       "country": "US", "consent": "yes", "interest": "pilot"},
                    headers={"Origin": ORIGIN})
    assert r.status_code == 200 and r.json() == {"ok": True}
    (row,) = rows(tmp)
    assert row["interest"] == "pilot" and row["edition"] is None


@pytest.mark.parametrize("edition,country,slug", [("in", "IN", "india"), ("us", "US", "us"), ("uk", "GB", "uk")])
def test_checklist_lead_minimal_fields(api, edition, country, slug):
    _, client, tmp = api
    r = client.post("/api/lead", json={"email": "Lead@Agency.example", "edition": edition, "interest": "checklist",
                                       "consent": "yes", "source_page": f"/{edition}/checklist"},
                    headers={"Origin": ORIGIN})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["ok"] is True and body["edition"] == edition
    assert body["download"] == f"/downloads/caegis-influencer-disclosure-checklist-2026-{slug}.pdf"
    (row,) = rows(tmp)
    assert row["email"] == "lead@agency.example"
    assert row["interest"] == "checklist" and row["edition"] == edition and row["country"] == country
    assert row["name"] == "" and row["company"] == ""
    with (tmp / "leads.csv").open(newline="") as f:
        data = list(csv.DictReader(f))
    assert data[0]["edition"] == edition and data[0]["interest"] == "checklist"


def test_checklist_source_alias_and_explicit_country(api):
    _, client, tmp = api
    r = client.post("/api/lead", json={"email": "x@brand.example", "edition": "uk", "source": "checklist",
                                       "country": "OTHER", "consent": "on", "name": "Sam", "company": "Brand Co"},
                    headers={"Origin": ORIGIN})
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
    r = client.post("/api/lead", json=payload, headers={"Origin": ORIGIN})
    assert r.status_code == 422 and missing in r.json()["error"]
    assert rows(tmp) == []


def test_checklist_form_post_redirects_to_regional_thanks(api):
    _, client, tmp = api
    r = client.post("/api/lead", data={"email": "f@agency.example", "edition": "in", "interest": "checklist",
                                       "consent": "yes"}, headers={"Origin": ORIGIN}, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/in/checklist-thanks"
    assert rows(tmp)[0]["edition"] == "in"


def test_honeypot_stores_nothing(api):
    _, client, tmp = api
    r = client.post("/api/lead", json={"email": "bot@spam.example", "edition": "us", "interest": "checklist",
                                       "consent": "yes", "website": "http://spam"}, headers={"Origin": ORIGIN})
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
    conn = sqlite3.connect(tmp_path / "leads.sqlite3")
    conn.execute("""CREATE TABLE leads (
        id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL,
        name TEXT NOT NULL, email TEXT NOT NULL, company TEXT NOT NULL, role TEXT, country TEXT NOT NULL,
        creators TEXT, platforms TEXT, interest TEXT, message TEXT, updates_opt_in INTEGER NOT NULL DEFAULT 0,
        consent INTEGER NOT NULL, source_page TEXT, ip_hash TEXT, user_agent TEXT)""")
    conn.execute("INSERT INTO leads (created_at,name,email,company,country,interest,consent) "
                 "VALUES ('2026-11-12T00:00:00+00:00','Old Lead','old@a.example','Old Co','IN','demo',1)")
    conn.commit()
    conn.close()
    with (tmp_path / "leads.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=old_fields)
        w.writeheader()
        w.writerow({"id": 1, "name": "Old Lead", "email": "old@a.example", "company": "Old Co", "country": "IN"})

    module = load_app(tmp_path, monkeypatch)
    with TestClient(module.app) as client:
        r = client.post("/api/lead", json={"email": "new@a.example", "edition": "us", "interest": "checklist",
                                           "consent": "yes"}, headers={"Origin": ORIGIN})
        assert r.status_code == 200
    got = rows(tmp_path)
    assert [g["email"] for g in got] == ["old@a.example", "new@a.example"]
    assert got[0]["edition"] is None and got[1]["edition"] == "us"
    with (tmp_path / "leads.csv").open(newline="") as f:
        reader = csv.DictReader(f)
        assert reader.fieldnames == module.FIELDS
        data = list(reader)
    assert [d["email"] for d in data] == ["old@a.example", "new@a.example"]
    assert data[0]["name"] == "Old Lead" and data[1]["edition"] == "us"
