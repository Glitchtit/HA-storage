"""The same product added from the web UI (with the product's own unit_id) and
from HA (todo / integration services / HA-stock, with no unit_id) must merge
into one open shopping row, not two (WRE-855). A genuinely different explicit
unit still makes a second row."""
from __future__ import annotations

import os
import sys
import tempfile
import uuid
from pathlib import Path

os.environ.setdefault("DATA_DIR", tempfile.mkdtemp())
os.makedirs(os.path.join(os.environ["DATA_DIR"], "images", "products"), exist_ok=True)
os.makedirs(os.path.join(os.environ["DATA_DIR"], "images", "recipes"), exist_ok=True)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def _u(abbr):
    return next(u["id"] for u in client.get("/api/units").json() if u["abbreviation"] == abbr)


def _product(unit_abbr):
    return client.post("/api/products", json={
        "name": f"Merge-{uuid.uuid4().hex[:6]}",
        "unit_id": _u(unit_abbr),
    }).json()["id"]


def _rows(pid):
    return [r for r in client.get("/api/shopping-list").json() if r["product_id"] == pid]


def test_web_then_ha_add_merges():
    pid = _product("kpl")
    a = client.post("/api/shopping-list", json={"product_id": pid, "amount": 1, "unit_id": _u("kpl")})
    assert a.status_code == 201, a.text
    b = client.post("/api/shopping-list", json={"product_id": pid, "amount": 1})  # HA: no unit_id
    assert b.status_code == 200, b.text
    rows = _rows(pid)
    assert len(rows) == 1, rows
    assert rows[0]["amount"] == 2


def test_ha_then_web_add_merges():
    pid = _product("kpl")
    a = client.post("/api/shopping-list", json={"product_id": pid, "amount": 1})  # HA: no unit_id
    assert a.status_code == 201, a.text
    b = client.post("/api/shopping-list", json={"product_id": pid, "amount": 1, "unit_id": _u("kpl")})
    assert b.status_code == 200, b.text
    rows = _rows(pid)
    assert len(rows) == 1, rows
    assert rows[0]["amount"] == 2


def test_ha_add_does_not_merge_into_gram_row():
    pid = _product("g")
    a = client.post("/api/shopping-list", json={"product_id": pid, "amount": 500, "unit_id": _u("g")})
    assert a.status_code == 201, a.text
    b = client.post("/api/shopping-list", json={"product_id": pid, "amount": 1})  # HA: no unit_id
    assert b.status_code == 201, b.text
    rows = _rows(pid)
    assert len(rows) == 2, rows
    assert sorted(r["amount"] for r in rows) == [1, 500]


def test_gram_add_does_not_merge_into_ha_row():
    pid = _product("g")
    a = client.post("/api/shopping-list", json={"product_id": pid, "amount": 1})  # HA: no unit_id
    assert a.status_code == 201, a.text
    b = client.post("/api/shopping-list", json={"product_id": pid, "amount": 500, "unit_id": _u("g")})
    assert b.status_code == 201, b.text
    rows = _rows(pid)
    assert len(rows) == 2, rows
    assert sorted(r["amount"] for r in rows) == [1, 500]


def test_different_unit_stays_a_second_row():
    pid = _product("kpl")
    a = client.post("/api/shopping-list", json={"product_id": pid, "amount": 1, "unit_id": _u("kpl")})
    assert a.status_code == 201, a.text
    b = client.post("/api/shopping-list", json={"product_id": pid, "amount": 1, "unit_id": _u("g")})
    assert b.status_code == 201, b.text
    rows = _rows(pid)
    assert len(rows) == 2, rows
    assert sorted(r["unit_id"] for r in rows) == sorted([_u("kpl"), _u("g")])