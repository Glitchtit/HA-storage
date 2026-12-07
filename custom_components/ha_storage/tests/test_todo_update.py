"""Tests for StorageShoppingListTodo.async_update_todo_item / async_delete_todo_items.

These two methods must surface Storage failures (4xx/5xx or a dead connection)
instead of only logging them. Needs the `homeassistant` package (skipped in a
bare pytest environment); the add-on HTTP API is faked by swapping the module's
httpx.AsyncClient, as in test_todo_create.py.
"""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("homeassistant")

# Import the integration as a package so its relative imports resolve.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import httpx  # noqa: E402
from homeassistant.components.todo import TodoItem, TodoItemStatus  # noqa: E402
from homeassistant.exceptions import HomeAssistantError  # noqa: E402

from ha_storage import todo as todo_mod  # noqa: E402

ADDON_URL = "http://storage:8100"


class _FakeClient:
    """Records the calls and answers with whatever the current test configured."""

    puts: list[tuple[str, dict]] = []
    deletes: list[str] = []
    put_response: httpx.Response | None = None
    put_raises: Exception | None = None
    delete_response: httpx.Response | None = None
    delete_raises: Exception | None = None

    def __init__(self, *args, **kwargs):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    async def put(self, url, json=None):
        _FakeClient.puts.append((url, json))
        if _FakeClient.put_raises is not None:
            raise _FakeClient.put_raises
        return _FakeClient.put_response

    async def delete(self, url):
        _FakeClient.deletes.append(url)
        if _FakeClient.delete_raises is not None:
            raise _FakeClient.delete_raises
        return _FakeClient.delete_response


@pytest.fixture
def entity(monkeypatch):
    _FakeClient.puts = []
    _FakeClient.deletes = []
    _FakeClient.put_response = None
    _FakeClient.put_raises = None
    _FakeClient.delete_response = None
    _FakeClient.delete_raises = None
    monkeypatch.setattr(todo_mod.httpx, "AsyncClient", _FakeClient)

    refreshed: list[bool] = []

    async def _refresh():
        refreshed.append(True)

    coordinator = SimpleNamespace(
        data={"products": [], "shopping": []},
        addon_url=ADDON_URL,
        async_request_refresh=_refresh,
    )
    ent = todo_mod.StorageShoppingListTodo(coordinator, SimpleNamespace(entry_id="e1"))
    ent.refreshed = refreshed
    return ent


def _item():
    return TodoItem(
        uid="7",
        summary="Kaurajuoma",
        status=TodoItemStatus.COMPLETED,
    )


# --- update ------------------------------------------------------------------


async def test_update_bad_status_raises(entity):
    # raise_for_status() needs a request attached, like a real httpx.Response.
    _FakeClient.put_response = httpx.Response(
        500, request=httpx.Request("PUT", "http://x")
    )
    with pytest.raises(HomeAssistantError):
        await entity.async_update_todo_item(_item())
    assert _FakeClient.puts == [
        (f"{ADDON_URL}/api/shopping-list/7", {"done": True})
    ]
    assert entity.refreshed == []


async def test_update_connection_error_raises(entity):
    _FakeClient.put_raises = httpx.ConnectError("boom")
    with pytest.raises(HomeAssistantError):
        await entity.async_update_todo_item(_item())
    assert entity.refreshed == []


async def test_update_success_refreshes_once(entity):
    _FakeClient.put_response = httpx.Response(
        200, request=httpx.Request("PUT", "http://x")
    )
    await entity.async_update_todo_item(_item())
    assert entity.refreshed == [True]


# --- delete ------------------------------------------------------------------


async def test_delete_bad_status_raises(entity):
    _FakeClient.delete_response = httpx.Response(
        500, request=httpx.Request("DELETE", "http://x")
    )
    with pytest.raises(HomeAssistantError):
        await entity.async_delete_todo_items(["7"])
    assert _FakeClient.deletes == [f"{ADDON_URL}/api/shopping-list/7"]
    assert entity.refreshed == []


async def test_delete_connection_error_raises(entity):
    _FakeClient.delete_raises = httpx.ConnectError("boom")
    with pytest.raises(HomeAssistantError):
        await entity.async_delete_todo_items(["7"])
    assert entity.refreshed == []