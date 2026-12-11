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
from homeassistant.exceptions import (  # noqa: E402
    HomeAssistantError,
    ServiceValidationError,
)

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


@pytest.fixture
def entity_with_rows(entity):
    """The entity above, but with products and shopping rows it can look up.

    Row 5 and 7 are hand-typed (product "Muistilappu" + a note); row 6 is a
    product row ("Maito"). 7 asks for two, so its summary carries " ×2".
    """
    entity.coordinator.data = {
        "products": [{"id": 1, "name": "Muistilappu"}, {"id": 2, "name": "Maito"}],
        "shopping": [
            {"id": 5, "product_id": 1, "amount": 1, "done": 0, "note": "Paristoja"},
            {"id": 6, "product_id": 2, "amount": 1, "done": 0},
            {"id": 7, "product_id": 1, "amount": 2, "done": 0, "note": "Paristoja"},
        ],
    }
    _FakeClient.put_response = httpx.Response(200, request=httpx.Request("PUT", "http://x"))
    return entity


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


async def test_rename_typed_row_sends_new_note(entity_with_rows):
    """A renamed hand-typed row is saved, not silently undone."""
    await entity_with_rows.async_update_todo_item(
        TodoItem(uid="5", summary="AA-paristoja", status=TodoItemStatus.NEEDS_ACTION)
    )
    assert _FakeClient.puts == [
        (f"{ADDON_URL}/api/shopping-list/5", {"done": False, "note": "AA-paristoja"})
    ]
    assert entity_with_rows.refreshed == [True]


async def test_rename_product_row_is_refused(entity_with_rows):
    """A product's name lives in Storage, so the to-do card says so and sends nothing."""
    with pytest.raises(ServiceValidationError) as err:
        await entity_with_rows.async_update_todo_item(
            TodoItem(uid="6", summary="Kaurajuoma", status=TodoItemStatus.NEEDS_ACTION)
        )
    assert "Rename products in Storage" in str(err.value)
    assert _FakeClient.puts == []
    assert entity_with_rows.refreshed == []


async def test_rename_keeps_the_amount_suffix_out_of_the_note(entity_with_rows):
    """Row 7 shows "Paristoja ×2"; renaming it stores only the typed text."""
    await entity_with_rows.async_update_todo_item(
        TodoItem(uid="7", summary="AA-paristoja ×2", status=TodoItemStatus.NEEDS_ACTION)
    )
    assert _FakeClient.puts == [
        (f"{ADDON_URL}/api/shopping-list/7", {"done": False, "note": "AA-paristoja"})
    ]


async def test_completing_a_row_sends_only_done(entity_with_rows):
    """Unchanged behaviour: a check/uncheck PUTs nothing but `done`."""
    await entity_with_rows.async_update_todo_item(
        TodoItem(uid="6", summary="Maito", status=TodoItemStatus.COMPLETED)
    )
    assert _FakeClient.puts == [(f"{ADDON_URL}/api/shopping-list/6", {"done": True})]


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