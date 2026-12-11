"""Storage – Todo entity backed by the shopping list."""

from __future__ import annotations

import logging

import httpx
from homeassistant.components.todo import (
    TodoItem,
    TodoItemStatus,
    TodoListEntity,
    TodoListEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import intent
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util.ssl import get_default_context

from .const import DOMAIN
from .coordinator import StorageCoordinator
from .lookup import async_lookup_product
from .resolver import describe_add_failure, resolve_product_by_name
from .summary import NOTE_SENTINEL_NAME, shopping_groups, todo_summary

HAND_TYPED_NOTE = "Typed by hand: say it word for word, do not translate or rename it."

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: StorageCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([StorageShoppingListTodo(coordinator, entry)])


class ShoppingListAddError(intent.IntentHandleError, ServiceValidationError):
    """A shopping-list add that failed because the name didn't resolve.

    Subclasses both so the message reaches every caller: HA's intent layer
    passes IntentErrors through to the Assist/LLM agent (any other exception is
    masked as "Error handling HassListAddItem"), and the REST API returns a
    ServiceValidationError as HTTP 400 with the message.
    """


class StorageShoppingListTodo(CoordinatorEntity, TodoListEntity):
    """The Storage shopping list, exposed as a HA todo entity.

    Read + check/uncheck + delete + create are supported. Shopping items must
    tie to a Storage product, so create resolves the free-text summary to an
    existing product the same way as the `ha_storage.add_to_shopping_list_by_name`
    service: Storage's alias lookup first, then the name resolver. Ambiguous or unknown
    names raise ShoppingListAddError with a readable message instead of adding
    a product-less row. Callers that need a structured result should still use
    the by-name service.
    """

    _attr_supported_features = (
        TodoListEntityFeature.CREATE_TODO_ITEM
        | TodoListEntityFeature.UPDATE_TODO_ITEM
        | TodoListEntityFeature.DELETE_TODO_ITEM
    )

    def __init__(self, coordinator: StorageCoordinator, entry: ConfigEntry):
        super().__init__(coordinator)
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_shopping_list"
        self._attr_name = "Storage Shopping List"
        self._attr_icon = "mdi:cart"

    @property
    def extra_state_attributes(self) -> dict:
        """Open rows per product group, for dashboards that show the list by aisle."""
        data = self.coordinator.data
        return {"groups": shopping_groups(data.get("shopping", []), data.get("products", []), data.get("product_groups", {}))}

    @property
    def todo_items(self) -> list[TodoItem]:
        items: list[TodoItem] = []
        product_names = {p["id"]: p["name"] for p in self.coordinator.data.get("products", [])}
        for it in self.coordinator.data.get("shopping", []):
            status = TodoItemStatus.COMPLETED if it.get("done") else TodoItemStatus.NEEDS_ACTION
            note = (it.get("note") or "").strip() or None
            # A hand-typed row's note is its summary; the description tells assistants not to paraphrase it.
            typed = note and product_names.get(it["product_id"]) == NOTE_SENTINEL_NAME
            items.append(
                TodoItem(
                    uid=str(it["id"]),
                    summary=todo_summary(it, product_names),
                    status=status,
                    description=HAND_TYPED_NOTE if typed else note,
                )
            )
        return items

    async def async_create_todo_item(self, item: TodoItem) -> None:
        """Add an item to the shopping list by resolving its text to a product."""
        name = (item.summary or "").strip()
        if not name:
            raise ShoppingListAddError("The shopping list item needs a product name.")

        products = self.coordinator.data.get("products") if self.coordinator.data else None
        try:
            result = await async_lookup_product(self.coordinator.addon_url, name)
            if result is None:
                if products is None:
                    async with httpx.AsyncClient(verify=get_default_context(), timeout=15) as client:
                        resp = await client.get(f"{self.coordinator.addon_url}/api/products")
                        resp.raise_for_status()
                        products = resp.json()

                status, result = resolve_product_by_name(name, products)
                if status != "added":
                    history = await self._async_purchase_history()
                    raise ShoppingListAddError(
                        describe_add_failure(
                            name, status, result if status == "ambiguous" else None, history
                        )
                    )

            payload: dict = {"product_id": result["id"], "amount": 1}
            if item.description:
                payload["note"] = item.description
            async with httpx.AsyncClient(verify=get_default_context(), timeout=10) as client:
                resp = await client.post(
                    f"{self.coordinator.addon_url}/api/shopping-list", json=payload
                )
                resp.raise_for_status()
        except HomeAssistantError:
            raise
        except Exception as exc:  # noqa: BLE001
            raise HomeAssistantError(
                f"Failed to add '{name}' to the Storage shopping list: {exc}"
            ) from exc
        await self.coordinator.async_request_refresh()

    async def _async_purchase_history(self) -> list[dict]:
        """Past year's most-purchased products, or [] if unavailable."""
        try:
            async with httpx.AsyncClient(verify=get_default_context(), timeout=10) as client:
                resp = await client.get(
                    f"{self.coordinator.addon_url}/api/stats/top-purchased",
                    params={"days": 365, "limit": 100},
                )
                resp.raise_for_status()
                return resp.json()
        except (httpx.HTTPError, OSError, ValueError) as err:
            _LOGGER.debug("Purchase history unavailable: %s", err)
            return []

    def _rename_note(self, item: TodoItem, done: bool) -> dict | None:
        """The PUT body for a renamed item, or None if the rename changes nothing.

        A renamed hand-typed row stores its text in `note`, so the body carries the
        new text; a renamed product row is refused, since its name lives in Storage.
        Raises ServiceValidationError before any HTTP call in both cases.
        """
        data = self.coordinator.data or {}
        product_names = {p["id"]: p["name"] for p in data.get("products", [])}
        row = next(
            (it for it in data.get("shopping", []) if str(it["id"]) == item.uid), None
        )
        if row is None or item.summary is None:
            return None
        current = todo_summary(row, product_names)
        new_text = item.summary.strip()
        if new_text == current:
            return None
        if not new_text:
            raise ServiceValidationError("The shopping list item needs a text.")

        note = (row.get("note") or "").strip()
        # Same test as `typed` in todo_items: the note is the summary.
        if product_names.get(row["product_id"]) != NOTE_SENTINEL_NAME or not note:
            raise ServiceValidationError(
                "Rename products in Storage; the to-do list shows the product name"
            )
        # todo_summary may have appended a suffix (e.g. " ×2"); keep it out of the note.
        if current.startswith(note):
            suffix = current[len(note) :]
            if suffix and new_text.endswith(suffix):
                new_text = new_text[: -len(suffix)]
        return {"done": done, "note": new_text}

    async def async_update_todo_item(self, item: TodoItem) -> None:
        done = item.status == TodoItemStatus.COMPLETED
        payload = self._rename_note(item, done) or {"done": done}
        try:
            async with httpx.AsyncClient(verify=get_default_context(), timeout=10) as client:
                resp = await client.put(
                    f"{self.coordinator.addon_url}/api/shopping-list/{item.uid}",
                    json=payload,
                )
                resp.raise_for_status()
        except (httpx.HTTPError, OSError) as exc:
            raise HomeAssistantError(
                f"Failed to update '{item.summary}' in the Storage shopping list: {exc}"
            ) from exc
        await self.coordinator.async_request_refresh()

    async def async_delete_todo_items(self, uids: list[str]) -> None:
        try:
            async with httpx.AsyncClient(verify=get_default_context(), timeout=10) as client:
                for uid in uids:
                    resp = await client.delete(
                        f"{self.coordinator.addon_url}/api/shopping-list/{uid}"
                    )
                    resp.raise_for_status()
        except (httpx.HTTPError, OSError) as exc:
            raise HomeAssistantError(
                f"Failed to remove items from the Storage shopping list: {exc}"
            ) from exc
        await self.coordinator.async_request_refresh()
