"""Tests for WRE-830: deleting a product group that products still use."""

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

# raise_server_exceptions=False so a server error comes back as a response.
client = TestClient(app, raise_server_exceptions=False)


def _kpl_id() -> int:
    return next(u["id"] for u in client.get("/api/units").json() if u["abbreviation"] == "kpl")


def _create_group(prefix: str) -> dict:
    name = f"{prefix}-{uuid.uuid4().hex[:8]}"
    r = client.post("/api/product-groups", json={"name": name})
    assert r.status_code == 201
    return r.json()


class TestDeleteProductGroup:
    def test_delete_used_group_is_409(self):
        group = _create_group("UsedGroup")
        product_id = client.post(
            "/api/products",
            json={
                "name": f"UsedProduct-{uuid.uuid4().hex[:8]}",
                "unit_id": _kpl_id(),
                "product_group_id": group["id"],
            },
        ).json()["id"]

        r = client.delete(f"/api/product-groups/{group['id']}")
        assert r.status_code == 409
        detail = r.json()["detail"]
        assert "1 products" in detail
        assert group["name"] in detail

        # The product keeps its group instead of losing it to the foreign key.
        assert client.get(f"/api/products/{product_id}").json()["product_group_id"] == group["id"]

    def test_delete_unused_group_is_204(self):
        group = _create_group("UnusedGroup")

        r = client.delete(f"/api/product-groups/{group['id']}")
        assert r.status_code == 204
        assert all(g["id"] != group["id"] for g in client.get("/api/product-groups").json())

    def test_delete_missing_group_is_404(self):
        r = client.delete("/api/product-groups/999999")
        assert r.status_code == 404