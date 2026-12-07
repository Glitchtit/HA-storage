"""Tests for WRE-503: a plain-date History 'Until' includes that whole day."""

from __future__ import annotations

import os
import sys
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path

# Set up test env before importing app
os.environ.setdefault("DATA_DIR", tempfile.mkdtemp())
os.makedirs(os.path.join(os.environ["DATA_DIR"], "images", "products"), exist_ok=True)
os.makedirs(os.path.join(os.environ["DATA_DIR"], "images", "recipes"), exist_ok=True)

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def _kpl_id() -> int:
    return next(u["id"] for u in client.get("/api/units").json() if u["abbreviation"] == "kpl")


def _add_stock_product() -> int:
    """Create a product with a single unit in stock, return its id."""
    product_id = client.post(
        "/api/products", json={"name": f"HistProduct-{uuid.uuid4().hex[:8]}", "unit_id": _kpl_id()}
    ).json()["id"]
    r = client.post("/api/stock/add", json={"product_id": product_id, "amount": 1})
    assert r.status_code == 201
    return product_id


class TestHistoryUntilDate:
    def test_plain_date_until_includes_that_day(self):
        product_id = _add_stock_product()
        today = datetime.now(timezone.utc).date().isoformat()

        r = client.get("/api/history", params={"product_id": product_id, "since": today, "until": today})
        assert r.status_code == 200
        assert [e["id"] for e in r.json() if e["product_id"] == product_id]

    def test_full_timestamp_until_excludes_that_day(self):
        product_id = _add_stock_product()
        today = datetime.now(timezone.utc).date().isoformat()

        r = client.get(
            "/api/history",
            params={"product_id": product_id, "until": f"{today} 00:00:00"},
        )
        assert r.status_code == 200
        assert not [e for e in r.json() if e["product_id"] == product_id]