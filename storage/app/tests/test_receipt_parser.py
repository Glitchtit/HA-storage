"""One odd value from the vision AI (Finnish comma numbers, a string line, a
null store) used to throw away the whole receipt with a 500 (WRE-1060/1089).
"""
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


def _parse(monkeypatch, answer):
    """Stub the vision call with ``answer`` and POST it to the parse endpoint."""
    monkeypatch.setattr("receipt_parser.call_ai_vision_json", lambda *a, **k: answer)
    return client.post("/api/receipts/parse", json={"image_b64": "eA==", "mime_type": "image/jpeg"})


def test_comma_qty_is_parsed(monkeypatch):
    _product("Banaani comma qty")
    r = _parse(monkeypatch, {"store": "K-Ruoka", "lines": [{"raw_text": "BANAANI", "qty": "0,890", "price": 2.0}]})
    assert r.status_code == 200, r.text
    assert r.json()["lines"][0]["qty"] == 0.89


def test_comma_price_is_parsed(monkeypatch):
    _product("Banaani comma price")
    r = _parse(monkeypatch, {"store": "K-Ruoka", "lines": [{"raw_text": "BANAANI", "qty": 1, "price": "2,00"}]})
    assert r.status_code == 200, r.text
    assert r.json()["lines"][0]["price"] == 2.0


def test_string_line_is_skipped(monkeypatch):
    _product("Banaani string line")
    r = _parse(monkeypatch, {
        "store": "K-Ruoka",
        "lines": ["BANAANI 2,00", {"raw_text": "BANAANI", "qty": 1, "price": 2.0}],
    })
    assert r.status_code == 200, r.text
    lines = r.json()["lines"]
    assert len(lines) == 1, r.text
    assert lines[0]["raw_text"] == "BANAANI"


def test_null_store_falls_back_to_unknown(monkeypatch):
    _product("Banaani null store")
    r = _parse(monkeypatch, {"store": None, "lines": [{"raw_text": "BANAANI", "qty": 1, "price": 2.0}]})
    assert r.status_code == 200, r.text
    assert r.json()["store"] == "unknown"