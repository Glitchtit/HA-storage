"""A voice change waits for the user's yes: OnceTool.async_call enforces it.

confirm.check and once are covered on their own; this drives the gate in
llm.py, where a gated action meets the confirm check before it can act.
"""

from __future__ import annotations

import dataclasses
import importlib.util
import sys
import types
from pathlib import Path
from types import SimpleNamespace

import pytest
import voluptuous as vol

PKG_DIR = Path(__file__).resolve().parents[1]

# Every tool_input the stub ActionTool actually acted on, in call order.
CALLS: list = []


@dataclasses.dataclass
class ToolResult:
    data: dict


class ActionTool:
    """Stands in for homeassistant.helpers.llm.ActionTool in this test file."""

    def __init__(self, hass, domain, action):
        self.name = f"{domain}__{action}"
        self._action = action
        self.description = ""
        self.parameters = vol.Schema({})

    async def async_call(self, hass, tool_input, llm_context):
        CALLS.append(tool_input)
        return ToolResult(data={"done": True})


class LLMTools:
    def __init__(self, tools, prompt):
        self.tools = tools
        self.prompt = prompt


_STUBS = {
    "homeassistant": {},
    "homeassistant.components": {},
    "homeassistant.components.llm": {"LLMTools": LLMTools},
    "homeassistant.core": {"HomeAssistant": object, "callback": lambda f: f},
    "homeassistant.helpers": {},
    "homeassistant.helpers.llm": {
        "LLM_API_ASSIST": "assist",
        "LLMContext": object,
        "ToolResult": ToolResult,
        "ActionTool": ActionTool,
    },
}

_PKG = "ha_storage_under_test"


def _load_llm():
    # Load the real modules first when they are installed, so that the
    # restore below puts real packages (with a __path__) back in place
    # instead of our bare stubs; in a bare environment this is a no-op.
    for name in _STUBS:
        try:
            importlib.import_module(name)
        except ImportError:
            pass
    saved = {name: sys.modules.get(name) for name in _STUBS}
    for name, attrs in _STUBS.items():
        stub = types.ModuleType(name)
        for key, value in attrs.items():
            setattr(stub, key, value)
        sys.modules[name] = stub
    spec = importlib.util.spec_from_file_location(
        _PKG, str(PKG_DIR / "llm.py"), submodule_search_locations=[str(PKG_DIR)]
    )
    llm = importlib.util.module_from_spec(spec)
    sys.modules[_PKG] = llm
    spec.loader.exec_module(llm)
    # The loaded module keeps live references to the stubs, so put the
    # original sys.modules entries back for the other tests (test_setup's
    # importorskip among them).
    for name, original in saved.items():
        if original is None:
            sys.modules.pop(name, None)
        else:
            sys.modules[name] = original
    return llm


llm_mod = _load_llm()
once_mod = sys.modules[f"{_PKG}.once"]


@dataclasses.dataclass
class ToolInput:
    tool_name: str
    tool_args: dict


@pytest.fixture
def clock(monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(llm_mod.confirm, "time", SimpleNamespace(monotonic=lambda: now[0]))
    return now


@pytest.fixture
def tool(clock):
    llm_mod.confirm._asked.clear()
    llm_mod.confirm._approved.clear()
    once_mod._recent.clear()
    CALLS.clear()
    return llm_mod.OnceTool(None, "ha_storage", "consume_stock")


def preview(tool):
    return tool.async_call(
        None, ToolInput("ha_storage__consume_stock", {"product_id": 7, "amount": 1}), None
    )


async def test_preview_does_not_act_and_asks_for_a_yes(tool, clock):
    result = await preview(tool)
    assert result.data["done"] is False
    assert "confirm" in result.data["ask_user"]
    assert CALLS == []


async def test_yes_after_the_wait_acts_with_no_confirmed_in_the_call(tool, clock):
    await preview(tool)
    clock[0] += 5
    result = await tool.async_call(
        None,
        ToolInput("ha_storage__consume_stock", {"product_id": 7, "amount": 1, "confirmed": True}),
        None,
    )
    assert len(CALLS) == 1
    assert "confirmed" not in CALLS[0].tool_args
    assert result.data == {"done": True}


async def test_the_callers_args_keep_their_confirmed_flag(tool, clock):
    await preview(tool)
    clock[0] += 5
    args = {"product_id": 7, "amount": 1, "confirmed": True}
    tool_input = ToolInput("ha_storage__consume_stock", args)
    await tool.async_call(None, tool_input, None)
    assert len(CALLS) == 1
    assert tool_input.tool_args is args
    assert args["confirmed"] is True


async def test_confirmed_without_a_preview_does_not_act(tool, clock):
    result = await tool.async_call(
        None,
        ToolInput("ha_storage__consume_stock", {"product_id": 7, "amount": 1, "confirmed": True}),
        None,
    )
    assert result.data["done"] is False
    assert CALLS == []


async def test_yes_for_different_args_does_not_act(tool, clock):
    await preview(tool)
    clock[0] += 5
    result = await tool.async_call(
        None,
        ToolInput("ha_storage__consume_stock", {"product_id": 7, "amount": 2, "confirmed": True}),
        None,
    )
    assert result.data["done"] is False
    assert CALLS == []


def _fake_hass(products):
    """A hass whose first Storage entry holds these products."""
    return SimpleNamespace(
        data={"ha_storage": {"entry1": SimpleNamespace(data={"products": products})}}
    )


async def test_read_back_names_the_product_not_its_id(tool, clock):
    hass = _fake_hass([{"id": 7, "name": "Maito"}])
    result = await tool.async_call(
        hass, ToolInput("ha_storage__consume_stock", {"product_id": 7, "amount": 1}), None
    )
    assert "Maito" in result.data["ask_user"]
    assert "product id" not in result.data["ask_user"]
    assert CALLS == []
    # The yes still matches the same call, made with the real product_id.
    clock[0] += 5
    await tool.async_call(
        hass,
        ToolInput(
            "ha_storage__consume_stock", {"product_id": 7, "amount": 1, "confirmed": True}
        ),
        None,
    )
    assert len(CALLS) == 1
    assert CALLS[0].tool_args == {"product_id": 7, "amount": 1}


async def test_an_unknown_product_id_is_read_back_as_an_id(tool, clock):
    hass = _fake_hass([{"id": 7, "name": "Maito"}])
    result = await tool.async_call(
        hass, ToolInput("ha_storage__consume_stock", {"product_id": 99, "amount": 1}), None
    )
    assert "product id 99" in result.data["ask_user"]
    assert "Maito" not in result.data["ask_user"]


def test_read_only_tools_are_plain_action_tools():
    hass = SimpleNamespace(services=SimpleNamespace(has_service=lambda domain, service: True))
    tools = llm_mod.async_get_tools(hass, None, "assist")
    by_name = {t.name: type(t) for t in tools.tools}
    assert by_name["ha_storage__find_stock"] is ActionTool
    assert by_name["ha_storage__consume_stock"] is llm_mod.OnceTool
    assert llm_mod.async_get_tools(hass, None, "other") is None
