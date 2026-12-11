"""ha_storage.run_optimize turns Storage's refusal into a reason a person can read.

Needs the `homeassistant` package (skipped in a bare pytest environment).
"""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest

pytest.importorskip("homeassistant")

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from homeassistant.exceptions import HomeAssistantError, ServiceValidationError  # noqa: E402

from ha_storage import services as services_mod  # noqa: E402


class _Response:
    def __init__(self, payload, status_code=200):
        self._payload, self.status_code = payload, status_code

    def raise_for_status(self):
        if self.status_code >= 400:
            raise httpx.HTTPStatusError("refused", request=None, response=self)

    def json(self):
        return self._payload


class _Client:
    posts: list[dict] = []
    status = 200
    body: dict = {}

    def __init__(self, *args, **kwargs):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    async def post(self, url, json=None):
        _Client.posts.append(json)
        return _Response(_Client.body, _Client.status)


class _Services:
    def __init__(self):
        self.handlers = {}

    def has_service(self, domain, name):
        return False

    def async_register(self, domain, name, handler, schema=None, supports_response=None):
        self.handlers[name] = handler


@pytest.fixture
def optimize(monkeypatch):
    """The run_optimize handler against a Storage answering `status`; yields (handler, refreshes)."""
    _Client.posts, _Client.status, _Client.body = [], 200, {}
    monkeypatch.setattr(services_mod.httpx, "AsyncClient", _Client)

    refreshes: list[bool] = []

    async def _refresh():
        refreshes.append(True)

    coordinator = SimpleNamespace(addon_url="http://storage:8100", async_request_refresh=_refresh)
    monkeypatch.setattr(services_mod, "_coordinators", lambda hass: [coordinator])
    hass = SimpleNamespace(services=_Services(), data={})
    services_mod.async_register_services(hass)
    return hass.services.handlers[services_mod.SERVICE_RUN_OPTIMIZE], refreshes


async def test_optimize_missing_groups_is_refused_with_storage_reason(optimize):
    handler, _ = optimize
    _Client.status = 400
    _Client.body = {"detail": "Nothing is missing: every product has a group"}
    with pytest.raises(ServiceValidationError) as exc:
        await handler(SimpleNamespace(data={"only_missing": True}))
    assert "Nothing is missing: every product has a group" in str(exc.value)
    assert _Client.posts == [{"ungrouped_only": True}]


async def test_optimize_already_running_says_so(optimize):
    handler, _ = optimize
    _Client.status = 409
    _Client.body = {"detail": "Optimize already running (task ab12)"}
    with pytest.raises(ServiceValidationError) as exc:
        await handler(SimpleNamespace(data={}))
    assert "Optimize already running (task ab12)" in str(exc.value)


async def test_a_storage_failure_is_an_error_the_assistant_can_read(optimize):
    handler, _ = optimize
    _Client.status = 500
    with pytest.raises(HomeAssistantError) as exc:
        await handler(SimpleNamespace(data={}))
    assert not isinstance(exc.value, ServiceValidationError)


async def test_a_started_optimize_refreshes_once(optimize):
    handler, refreshes = optimize
    await handler(SimpleNamespace(data={}))
    assert _Client.posts == [{}]
    assert len(refreshes) == 1