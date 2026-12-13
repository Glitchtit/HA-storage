"""Factory reset must wipe every table, not only the ones it knew about."""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

# Set up test env before importing app (same pattern as test_api.py)
os.environ.setdefault("DATA_DIR", tempfile.mkdtemp())
os.makedirs(os.path.join(os.environ["DATA_DIR"], "images", "products"), exist_ok=True)
os.makedirs(os.path.join(os.environ["DATA_DIR"], "images", "recipes"), exist_ok=True)

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest
from fastapi.testclient import TestClient

import main
from database import get_db, init_db
from main import app

client = TestClient(app)


@pytest.fixture
def own_db(tmp_path, monkeypatch):
    """Reset a database of its own, not the one the other test modules share."""
    db_path = tmp_path / "storage.db"
    conn = get_db(db_path)
    init_db(conn)
    conn.close()
    monkeypatch.setattr(main, "DB_PATH", db_path)
    monkeypatch.setattr(main, "DATA_DIR", tmp_path)
    return db_path


def _unit_id(abbr: str) -> int:
    return next(u["id"] for u in client.get("/api/units").json() if u["abbreviation"] == abbr)


def _make_product(name: str, **extra) -> int:
    r = client.post("/api/products", json={"name": name, "unit_id": _unit_id("kpl"), **extra})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def test_reset_wipes_history_aliases_bundles_and_stores(own_db):
    old = _make_product("OldMilk", kind="concept")  # aliases need a concept
    assert client.post("/api/stock/add", json={"product_id": old, "amount": 3}).status_code == 201
    assert client.post(f"/api/products/{old}/aliases", json={"alias": "vanhamaito"}).status_code < 300
    r = client.post("/api/bundles", json={"name": "OldBundle", "items": [{"product_id": old}]})
    assert r.status_code < 300, r.text
    assert client.put("/api/stores/N1", json={"name": "OldStore"}).status_code == 200

    r = client.post("/api/reset")
    assert r.status_code == 200, r.text

    new = _make_product("BrandNew")
    assert new == old  # ids restart, which is why old rows must be gone
    assert client.get(f"/api/history/product/{new}").json() == []
    assert client.get("/api/bundles").json() == []
    assert client.get("/api/stores").json() == []
    conn = get_db(own_db)
    try:
        assert conn.execute("SELECT COUNT(*) AS n FROM product_aliases").fetchone()["n"] == 0
        assert conn.execute("SELECT COUNT(*) AS n FROM stock_history").fetchone()["n"] == 0
    finally:
        conn.close()

    # Defaults are seeded again
    assert client.get("/api/units").json()
    assert client.get("/api/locations").json()


def test_reset_keeps_the_ai_settings_from_the_options(own_db, tmp_path, monkeypatch):
    import json

    import database

    opts = tmp_path / "options.json"
    opts.write_text(json.dumps({"ai_provider": "claude", "claude_api_key": "sk-test"}))
    monkeypatch.setattr(database, "_OPTIONS_FILE", opts)
    conn = get_db(own_db)
    try:
        database.sync_from_options(conn)
    finally:
        conn.close()
    before = client.get("/api/config/ai").json()
    assert before["provider"] == "claude" and before["claude_api_key"] == "sk-test"

    assert client.post("/api/reset").status_code == 200

    after = client.get("/api/config/ai").json()
    assert after["provider"] == "claude"
    assert after["claude_api_key"] == "sk-test"
