"""The "Storage Barcode Queue" sensor counts pending rows only, like the web
Dashboard, instead of every row ever written.

HA-scraper marks rows done and nobody deletes them, so counting the whole
queue made the sensor grow without limit.
Needs the `homeassistant` and `httpx` packages (skipped in a bare pytest
environment).
"""

from __future__ import annotations

import asyncio
import sys
import types
from pathlib import Path

import httpx
import pytest

pytest.importorskip("homeassistant")
pytest.importorskip("httpx")

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ha_storage import coordinator, sensor  # noqa: E402

QUEUE = [
    {"id": 1, "barcode": "6410405204806", "status": "done"},
    {"id": 2, "barcode": "6410405000000", "status": "error"},
    {"id": 3, "barcode": "6410400000001", "status": "pending"},
]


def handler(request):
    p = request.url.path
    if p == "/api/barcode-queue":
        st = request.url.params.get("status")
        return httpx.Response(200, json=[q for q in QUEUE if not st or q["status"] == st])
    if p in ("/api/health", "/api/ai/optimize"):
        return httpx.Response(200, json={"status": "idle"})
    return httpx.Response(200, json=[])


def test_barcode_queue_sensor_counts_pending_only(monkeypatch):
    c = coordinator.StorageCoordinator.__new__(coordinator.StorageCoordinator)
    c.addon_url, c.expiring_within_days = "http://addon", 3
    monkeypatch.setattr(coordinator, "get_default_context", lambda: None)
    real = httpx.AsyncClient
    monkeypatch.setattr(
        coordinator.httpx,
        "AsyncClient",
        lambda **kw: real(transport=httpx.MockTransport(handler)),
    )
    data = asyncio.run(c._async_update_data())
    s = sensor.StorageBarcodeQueueSensor.__new__(sensor.StorageBarcodeQueueSensor)
    s.coordinator = types.SimpleNamespace(data=data)
    assert s.native_value == 1