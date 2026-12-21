"""Adding stock or a shopping row refuses an amount of 0 or less: the update
models already have ``gt=0``, the add models did not (WRE-982)."""
from __future__ import annotations

import os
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


def _product(name):
    kpl = next(u["id"] for u in client.get("/api/units").json() if u["abbreviation"] == "kpl")
    r = client.post("/api/products", json={"name": name, "unit_id": kpl})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def test_a_negative_stock_amount_is_refused():
    pid = _product("add-amount negative stock")
    r = client.post("/api/stock/add", json={"product_id": pid, "amount": -2})
    assert r.status_code == 422, r.text
    assert client.get(f"/api/stock/product/{pid}").json() == []


def test_a_zero_shopping_amount_is_refused():
    pid = _product("add-amount zero shopping")
    r = client.post("/api/shopping-list", json={"product_id": pid, "amount": 0})
    assert r.status_code == 422, r.text
    assert [i for i in client.get("/api/shopping-list").json() if i["product_id"] == pid] == []