"""A Storage 5xx fails the update instead of looking like empty data.

When the add-on is restarting or crashing it answers 500/502/503. Reading the
body of such a response gave an empty list, so stock sensors dropped to 0 and
the shopping-list to-do emptied as if that were the truth. The five required
endpoints now call raise_for_status(), so the coordinator keeps its last data
and the entities go unavailable.
Needs the `homeassistant` and `httpx` packages (skipped in a bare pytest
environment).
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import httpx
import pytest

pytest.importorskip("homeassistant")
pytest.importorskip("httpx")

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from homeassistant.helpers.update_coordinator import UpdateFailed  # noqa: E402

from ha_storage import coordinator  # noqa: E402

STOCK_ROW = {
    "product_id": "p1",
    "amount": 2,
    "min_stock_amount": 3,
    "unit": "pcs",
}

OK_RESPONSES = {
    "/api/health": (200, {"status": "ok"}),
    "/api/ai/optimize": (200, {"status": "idle", "task_id": None}),
}


def _build(handler):
    """A coordinator whose HTTP client talks to `handler` instead of the network."""
    c = coordinator.StorageCoordinator.__new__(coordinator.StorageCoordinator)
    c.addon_url = "http://addon"
    c.expiring_within_days = 3
    monkey = pytest.MonkeyPatch()
    monkey.setattr(coordinator, "get_default_context", lambda: None)
    real = httpx.AsyncClient
    monkey.setattr(
        coordinator.httpx,
        "AsyncClient",
        lambda **kw: real(transport=httpx.MockTransport(handler)),
    )
    return c, monkey


def _handler(failing_path, failing_status, failing_body=None, stock=None):
    """Answer 200/[] for every path, except `failing_path`."""

    def handler(request):
        path = request.url.path
        if path == failing_path:
            return httpx.Response(failing_status, json=failing_body or {})
        if path == "/api/stock":
            return httpx.Response(200, json=stock if stock is not None else [])
        if path in OK_RESPONSES:
            code, body = OK_RESPONSES[path]
            return httpx.Response(code, json=body)
        return httpx.Response(200, json=[])

    return handler


def test_stock_500_fails_the_update():
    c, monkey = _build(_handler("/api/stock", 500))
    try:
        with pytest.raises(UpdateFailed):
            asyncio.run(c._async_update_data())
    finally:
        monkey.undo()


def test_shopping_list_503_fails_the_update():
    c, monkey = _build(_handler("/api/shopping-list", 503))
    try:
        with pytest.raises(UpdateFailed):
            asyncio.run(c._async_update_data())
    finally:
        monkey.undo()


def test_optional_barcodes_404_is_tolerated():
    c, monkey = _build(_handler("/api/barcode-queue", 404))
    try:
        data = asyncio.run(c._async_update_data())
    finally:
        monkey.undo()
    assert data["barcodes"] == []


def test_all_200_returns_the_fetched_data():
    c, monkey = _build(_handler("/api/health", 200, stock=[STOCK_ROW]))
    try:
        data = asyncio.run(c._async_update_data())
    finally:
        monkey.undo()
    assert data["stock"] == [STOCK_ROW]


def test_digest_timeout_is_tolerated():
    # The digest is optional: a fetch that raises (here a timeout) leaves the
    # digest sensors at their defaults instead of failing the whole refresh.
    base = _handler("/nope", 200)

    def handler(request):
        if request.url.path == "/api/stats/digest":
            raise httpx.ReadTimeout("digest slow", request=request)
        return base(request)

    c, monkey = _build(handler)
    try:
        data = asyncio.run(c._async_update_data())
    finally:
        monkey.undo()
    assert data["digest"] is None
