"""Editing the quantity of a minimum-stock (auto-added) shopping row makes it
the user's row, so /shopping-list/sync no longer resets it to the deficit
(WRE-805). HA-stock's stepper turns a gram requirement into packages with
{amount: N, unit_id: null}; the next sync used to put the gram deficit back
as that many packages."""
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


def _min_stock_row(unit, min_amount):
    pid = client.post("/api/products", json={
        "name": f"Auto-{uuid.uuid4().hex[:6]}", "unit_id": _u(unit),
        "min_stock_amount": min_amount}).json()["id"]
    client.post("/api/shopping-list/sync")
    return pid, _only_row(pid)


def _only_row(pid):
    rows = [r for r in client.get("/api/shopping-list").json() if r["product_id"] == pid]
    assert len(rows) == 1, rows
    return rows[0]


def test_packages_on_gram_row_survive_sync():
    pid, row = _min_stock_row("g", 500)
    assert row["auto_added"] and row["amount"] == 500
    r = client.put(f"/api/shopping-list/{row['id']}", json={"amount": 2, "unit_id": None})
    assert r.status_code == 200, r.text
    assert not r.json()["auto_added"]
    client.post("/api/shopping-list/sync")
    row = _only_row(pid)
    assert row["amount"] == 2 and row["unit_id"] is None


def test_raised_amount_survives_sync():
    pid, row = _min_stock_row("kpl", 2)
    client.put(f"/api/shopping-list/{row['id']}", json={"amount": 4})
    client.post("/api/shopping-list/sync")
    assert _only_row(pid)["amount"] == 4


def test_other_edits_keep_row_automatic():
    pid, row = _min_stock_row("kpl", 2)
    r = client.put(f"/api/shopping-list/{row['id']}",
                   json={"note": "hyllyn takaa", "amount": row["amount"], "unit_id": row["unit_id"]})
    assert r.status_code == 200, r.text
    assert r.json()["auto_added"]
