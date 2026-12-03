"""Hands Storage's actions to voice assistants as Assist LLM tools.

Home Assistant (2026.11) asks every integration's llm.py for tools; without
this file an assistant sees no Storage action at all and treats "consume the
fries" as small talk.
"""

from __future__ import annotations

import dataclasses
import json

import voluptuous as vol

from homeassistant.components.llm import LLMTools
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.llm import LLM_API_ASSIST, ActionTool, LLMContext, ToolResult

from .const import DOMAIN
from . import confirm
from .once import once

# The shopping list is not here: it is the todo entity, which Assist already drives.
ACTIONS = ("find_stock", "consume_stock", "undo_consume", "add_stock", "undo_add_stock")

PROMPT = (
    "The household's food and supplies are tracked in Storage. When the user says"
    " something was eaten, used up, finished, consumed or thrown away, or asks"
    " what there is at home, that is a Storage instruction and never something"
    " for you to eat: look the item up with ha_storage__find_stock, then take it"
    " out of stock with ha_storage__consume_stock (spoiled when it went bad)."
    " When the user says only N are left, consume the amount in stock minus N,"
    " never N itself."
    " When the user says that was wrong, misheard or to undo it,"
    " ha_storage__undo_consume puts the last consume back; to fix the amount,"
    " undo and then consume the right amount."
    " Something bought or restocked goes in with ha_storage__add_stock"
    " (ha_storage__undo_add_stock with its stock_id takes it back), and"
    " ha_storage__find_stock with expiring_within_days answers what expires soon."
    " Consuming and adding need the user's yes: call without confirmed, say the"
    " read-back it returns in one short sentence (exact product, amount,"
    " location), and after a yes call again with confirmed=true."
)

# These act only after the user said yes to a read-back (confirm.py).
CONFIRM = ('consume_stock', 'add_stock')

# Everything else changes something, and must not do it twice on a replay.
READ_ONLY = ('find_stock',)


class OnceTool(ActionTool):
    """An action that changes something: a replayed call gets the first result,
    and a gated one acts only after the user's yes (confirm.py)."""

    def __init__(self, hass, domain, action):
        super().__init__(hass, domain, action)
        self._gated = action in CONFIRM
        if self._gated:
            self.description = f"{self.description or ''} {confirm.DESCRIPTION}".strip()
            self.parameters = self.parameters.extend(
                {vol.Optional("confirmed", description=confirm.FIELD): bool}
            )

    async def async_call(self, hass, tool_input, llm_context):
        # A copy: the chat log keeps tool_input, and an assistant reading its own
        # call back without the flag thinks it forgot it.
        call_args = dict(tool_input.tool_args)
        confirmed = bool(call_args.pop("confirmed", False))
        tool_input = dataclasses.replace(tool_input, tool_args=call_args)
        args = json.dumps(call_args, sort_keys=True, default=str)

        key = f"{self.name} {args}"
        if self._gated and (
            ask := confirm.check(
                key, confirmed, confirm.summarize(self._action, call_args)
            )
        ):
            return ToolResult(data=ask)
        return await once(
            key, lambda: ActionTool.async_call(self, hass, tool_input, llm_context)
        )


@callback
def async_get_tools(
    hass: HomeAssistant, llm_context: LLMContext, api_id: str
) -> LLMTools | None:
    """Return Storage's tools for the Assist API."""
    if api_id != LLM_API_ASSIST:
        return None
    tools = [
        (ActionTool if action in READ_ONLY else OnceTool)(hass, DOMAIN, action)
        for action in ACTIONS
        if hass.services.has_service(DOMAIN, action)
    ]
    return LLMTools(tools=tools, prompt=PROMPT) if tools else None
