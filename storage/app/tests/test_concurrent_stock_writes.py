"""Two phones using the same lot at once: consume, open, transfer and spoil read
the lots and then write computed amounts. Each must hold the write lock from
that read to its commit, or a parallel request overwrites the other's change
(WRE-866)."""
from __future__ import annotations

import os
import sys
import tempfile
import threading
import uuid
from pathlib import Path

os.environ.setdefault("DATA_DIR", tempfile.mkdtemp())
os.makedirs(os.path.join(os.environ["DATA_DIR"], "images", "products"), exist_ok=True)
os.makedirs(os.path.join(os.environ["DATA_DIR"], "images", "recipes"), exist_ok=True)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient
from main import app

client = TestClient(app, raise_server_exceptions=False)
N = 20


def _product(amount, location_id=None):
    kpl = next(u["id"] for u in client.get("/api/units").json() if u["abbreviation"] == "kpl")
    pid = client.post("/api/products", json={"name": f"Race {uuid.uuid4().hex[:8]}", "unit_id": kpl}).json()["id"]
    body = {"product_id": pid, "amount": amount}
    if location_id is not None:
        body["location_id"] = location_id
    assert client.post("/api/stock/add", json=body).status_code == 201
    return pid


def _at_once(path, body):
    barrier = threading.Barrier(N)
    results = []

    def worker():
        barrier.wait()
        r = client.post(path, json=body)
        results.append((r.status_code, r.json()))

    threads = [threading.Thread(target=worker) for _ in range(N)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert [code for code, _ in results if code >= 500] == []
    return results


def _lots(pid):
    return client.get(f"/api/stock/product/{pid}").json()


def test_parallel_consumes_all_land():
    pid = _product(N)
    results = _at_once("/api/stock/consume", {"product_id": pid, "amount": 1})
    assert sum(r.get("consumed", 0) for _, r in results) == N
    assert sum(e["amount"] for e in _lots(pid)) == 0


def test_parallel_opens_never_open_more_than_there_is():
    pid = _product(N // 2)
    results = _at_once("/api/stock/open", {"product_id": pid, "amount": 1})
    assert sum(r["opened"] for _, r in results) == N // 2
    assert sum(e["amount_opened"] for e in _lots(pid)) == N // 2


def test_parallel_transfers_move_each_unit_once():
    a = client.post("/api/locations", json={"name": f"Race A {uuid.uuid4().hex[:6]}"}).json()["id"]
    b = client.post("/api/locations", json={"name": f"Race B {uuid.uuid4().hex[:6]}"}).json()["id"]
    pid = _product(N // 2, location_id=a)
    results = _at_once("/api/stock/transfer",
                       {"product_id": pid, "from_location_id": a, "to_location_id": b, "amount": 1})
    assert sum(r.get("transferred", 0) for _, r in results) == N // 2
    lots = _lots(pid)
    assert sum(e["amount"] for e in lots if e["location_id"] == a) == 0
    assert sum(e["amount"] for e in lots if e["location_id"] == b) == N // 2


def test_parallel_spoils_of_one_lot_all_land():
    pid = _product(N)
    lot = _lots(pid)[0]["id"]
    results = _at_once(f"/api/stock/spoil/{lot}", {"amount": 1})
    assert sum(r.get("spoiled", 0) for code, r in results if code == 200) == N
    assert sum(e["amount"] for e in _lots(pid)) == 0
