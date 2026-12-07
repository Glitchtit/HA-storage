"""Tests for WRE-489: null best-before days and null required fields on update."""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

import pytest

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


def _create_product() -> int:
    r = client.post("/api/products", json={"name": "NullTest", "unit_id": _kpl_id()})
    assert r.status_code == 201
    return r.json()["id"]


class TestNullBestBeforeDays:
    def test_put_null_best_before_days(self):
        pid = _create_product()
        r = client.put(f"/api/products/{pid}", json={"default_best_before_days": None})
        assert r.status_code == 200
        assert r.json()["default_best_before_days"] is None
        assert client.get("/api/products").status_code == 200
        assert client.get(f"/api/products/{pid}").status_code == 200
        assert client.get("/api/stock").status_code == 200


class TestNullRequiredFields:
    @pytest.mark.parametrize("field", ["name", "unit_id", "active", "staple", "min_stock_amount"])
    def test_null_field_gives_400(self, field):
        pid = _create_product()
        r = client.put(f"/api/products/{pid}", json={field: None})
        assert r.status_code == 400
        assert field in r.json()["detail"]
        assert client.get("/api/products").status_code == 200