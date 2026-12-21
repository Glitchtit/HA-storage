"""Tests for WRE-503: a plain-date History 'Until' includes that whole day.

And for WRE-964: the plain local day is converted to UTC before it is compared
against the UTC created_at column.
"""

from __future__ import annotations

import os
import sys
import tempfile
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

# Set up test env before importing app
os.environ.setdefault("DATA_DIR", tempfile.mkdtemp())
os.makedirs(os.path.join(os.environ["DATA_DIR"], "images", "products"), exist_ok=True)
os.makedirs(os.path.join(os.environ["DATA_DIR"], "images", "recipes"), exist_ok=True)

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient
from main import app, get_connection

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


class TestHistoryLocalDayToUtc:
    """WRE-964: in Helsinki, since=until=2026-12-21 means the local day
    2026-12-21 00:00 … 2026-12-22 00:00, i.e. UTC 2026-12-20 22:00 …
    2026-12-21 22:00."""

    def _add_events(self) -> tuple[int, dict[str, int]]:
        """Insert two events with explicit created_at values.

        Returns the product id and, per created_at value, its history row id.
        """
        product_id = _add_stock_product()
        conn = get_connection()
        row_ids: dict[str, int] = {}
        for created_at in ("2026-12-20 22:30:00", "2026-12-21 23:00:00"):
            cur = conn.execute(
                "INSERT INTO stock_history (product_id, event_type, amount, created_at) "
                "VALUES (?, 'purchase', 1, ?)",
                (product_id, created_at),
            )
            row_ids[created_at] = cur.lastrowid
        conn.commit()
        return product_id, row_ids

    def test_since_and_until_are_local_days(self):
        previous_tz = os.environ.get("TZ")
        os.environ["TZ"] = "Europe/Helsinki"
        time.tzset()
        try:
            product_id, row_ids = self._add_events()
            r = client.get(
                "/api/history",
                params={"product_id": product_id, "since": "2026-12-21", "until": "2026-12-21"},
            )
        finally:
            if previous_tz is None:
                os.environ.pop("TZ", None)
            else:
                os.environ["TZ"] = previous_tz
            time.tzset()

        assert r.status_code == 200
        found = {e["id"] for e in r.json() if e["product_id"] == product_id}
        # The event at local 21.12 00:30 (UTC 12-20 22:30) belongs to the day,
        # the one at local 22.12 01:00 (UTC 12-21 23:00) does not.
        assert row_ids["2026-12-20 22:30:00"] in found
        assert row_ids["2026-12-21 23:00:00"] not in found