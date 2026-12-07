"""Tests for WRE-519: deleting a location that still holds stock."""

from __future__ import annotations

import os
import sys
import tempfile
import uuid
from pathlib import Path

# Set up test env before importing app
os.environ.setdefault("DATA_DIR", tempfile.mkdtemp())
os.makedirs(os.path.join(os.environ["DATA_DIR"], "images", "products"), exist_ok=True)
os.makedirs(os.path.join(os.environ["DATA_DIR"], "images", "recipes"), exist_ok=True)

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient
from main import app

# raise_server_exceptions=False so the pre-fix 500 comes back as a response.
client = TestClient(app, raise_server_exceptions=False)


def _kpl_id() -> int:
    return next(u["id"] for u in client.get("/api/units").json() if u["abbreviation"] == "kpl")


def _create_location(prefix: str) -> dict:
    name = f"{prefix}-{uuid.uuid4().hex[:8]}"
    r = client.post("/api/locations", json={"name": name})
    assert r.status_code == 201
    return r.json()


class TestDeleteLocationWithStock:
    def test_delete_location_with_stock_is_409(self):
        loc = _create_location("StockLoc")
        product_id = client.post(
            "/api/products", json={"name": f"StockProduct-{uuid.uuid4().hex[:8]}", "unit_id": _kpl_id()}
        ).json()["id"]
        r = client.post(
            "/api/stock/add",
            json={"product_id": product_id, "amount": 1, "location_id": loc["id"]},
        )
        assert r.status_code == 201

        r = client.delete(f"/api/locations/{loc['id']}")
        assert r.status_code == 409
        detail = r.json()["detail"]
        assert "stock" in detail
        assert loc["name"] in detail

        listed = client.get("/api/locations").json()
        assert any(l["id"] == loc["id"] for l in listed)

    def test_delete_location_used_only_by_product_is_204(self):
        loc = _create_location("ProductLoc")
        product_id = client.post(
            "/api/products",
            json={
                "name": f"ProductLoc-{uuid.uuid4().hex[:8]}",
                "unit_id": _kpl_id(),
                "location_id": loc["id"],
            },
        ).json()["id"]

        r = client.delete(f"/api/locations/{loc['id']}")
        assert r.status_code == 204
        assert client.get(f"/api/products/{product_id}").json()["location_id"] is None