"""A saved stock change must survive a broken minimum-stock sync: when the
sync raises after the change is committed, the five endpoints that call it
still answer success (WRE-623/WRE-656)."""
from __future__ import annotations

import os
import sqlite3
import sys
import tempfile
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


def _broken_sync(conn):
    raise sqlite3.OperationalError("database is locked")


def _mk(name):
    r = client.post("/api/products", json={"name": name, "unit_id": _u("kpl")})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def _add_stock(product_id, amount=3):
    r = client.post("/api/stock/add", json={"product_id": product_id, "amount": amount})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def _left(product_id):
    """The total amount still in stock for the product."""
    return sum(e["amount"] for e in client.get(f"/api/stock/product/{product_id}").json())


class TestSyncNeverFailsSavedChange:
    def test_consume_answers_success_when_sync_breaks(self, monkeypatch):
        pid = _mk("Jogurtti s623")
        _add_stock(pid)
        monkeypatch.setattr("routers.stock.sync_auto_shopping", _broken_sync)
        r = client.post("/api/stock/consume", json={"product_id": pid, "amount": 1})
        assert r.status_code == 200, r.text
        assert _left(pid) == 2

    def test_undo_consume_answers_success_when_sync_breaks(self, monkeypatch):
        pid = _mk("Maito s623")
        _add_stock(pid)
        r = client.post("/api/stock/consume", json={"product_id": pid, "amount": 1})
        assert r.status_code == 200, r.text
        monkeypatch.setattr("routers.stock.sync_auto_shopping", _broken_sync)
        r = client.post("/api/stock/consume/undo", json={"product_id": pid})
        assert r.status_code == 200, r.text
        assert _left(pid) == 3

    def test_delete_lot_answers_success_when_sync_breaks(self, monkeypatch):
        pid = _mk("Voileipä s623")
        lot_id = _add_stock(pid)
        monkeypatch.setattr("routers.stock.sync_auto_shopping", _broken_sync)
        r = client.delete(f"/api/stock/{lot_id}")
        assert r.status_code == 204, r.text
        assert _left(pid) == 0

    def test_spoil_lot_answers_success_when_sync_breaks(self, monkeypatch):
        pid = _mk("Kerma s623")
        lot_id = _add_stock(pid)
        monkeypatch.setattr("routers.stock.sync_auto_shopping", _broken_sync)
        r = client.post(f"/api/stock/spoil/{lot_id}", json={"amount": 1})
        assert r.status_code == 200, r.text
        assert _left(pid) == 2

    def test_product_update_answers_success_when_sync_breaks(self, monkeypatch):
        pid = _mk("Suolapulla s623")
        monkeypatch.setattr("routers.shopping.sync_auto_shopping", _broken_sync)
        r = client.put(f"/api/products/{pid}", json={"min_stock_amount": 2})
        assert r.status_code == 200, r.text
        detail = client.get(f"/api/products/{pid}").json()
        assert detail["min_stock_amount"] == 2