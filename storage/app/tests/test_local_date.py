"""Stock added without an explicit date must get the LOCAL date, not UTC (WRE-338)."""

from __future__ import annotations

import os
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

# Set up test env before importing app (same pattern as test_bundles.py)
os.environ.setdefault("DATA_DIR", tempfile.mkdtemp())
os.makedirs(os.path.join(os.environ["DATA_DIR"], "images", "products"), exist_ok=True)
os.makedirs(os.path.join(os.environ["DATA_DIR"], "images", "recipes"), exist_ok=True)

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def _kpl() -> int:
    units = client.get("/api/units").json()
    return next(u["id"] for u in units if u["abbreviation"] == "kpl")


def _mk(name: str) -> int:
    r = client.post("/api/products", json={"name": name, "unit_id": _kpl()})
    assert r.status_code == 201
    return r.json()["id"]


class TestLocalDate:
    def test_add_stock_uses_local_date(self):
        # Pick a timezone whose calendar date differs from UTC right now.
        tz = "Etc/GMT-14" if datetime.now(timezone.utc).hour >= 12 else "Etc/GMT+12"
        old_tz = os.environ.get("TZ")
        os.environ["TZ"] = tz
        time.tzset()
        try:
            pid = _mk("Local date product")
            r = client.post("/api/stock/add", json={"product_id": pid, "amount": 1})
            assert r.status_code == 201
            lots = client.get(f"/api/stock/product/{pid}").json()
            assert lots, "no stock lots returned"
            # Local date, computed while the test TZ is in effect.
            assert lots[0]["purchased_date"] == datetime.now().date().isoformat()
        finally:
            if old_tz is None:
                del os.environ["TZ"]
            else:
                os.environ["TZ"] = old_tz
            time.tzset()
