"""The add-on options are the source of truth for Storage's AI settings: a key
emptied or removed in the options is gone after the next start, both for
Storage's own AI calls and for the sister apps that ask /api/config/ai."""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("DATA_DIR", tempfile.mkdtemp())
os.makedirs(os.path.join(os.environ["DATA_DIR"], "images", "products"), exist_ok=True)
os.makedirs(os.path.join(os.environ["DATA_DIR"], "images", "recipes"), exist_ok=True)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest
from fastapi.testclient import TestClient
from main import app, get_connection

import ai_client
import database

client = TestClient(app)


@pytest.fixture
def opts(tmp_path, monkeypatch):
    path = tmp_path / "options.json"
    monkeypatch.setattr(database, "_OPTIONS_FILE", path)
    conn = get_connection()
    yield lambda **o: (path.write_text(json.dumps(o)), database.sync_from_options(conn))
    for key in ("ai_provider", "gemini_api_key", "claude_api_key", "claude_model"):
        conn.execute("DELETE FROM config WHERE key = ?", (key,))
    conn.commit()


def _cfg():
    return ai_client._get_ai_config(get_connection())


def test_emptied_gemini_key_is_gone(opts):
    opts(ai_provider="gemini", gemini_api_key="AIza-old")
    assert ai_client.is_configured(_cfg())

    opts(ai_provider="gemini", gemini_api_key="")
    assert _cfg()["gemini_api_key"] == ""
    assert not ai_client.is_configured(_cfg())
    assert client.get("/api/config/ai").json()["api_key"] == ""
    assert client.get("/api/config/ai-key").status_code == 404


def test_removed_claude_key_is_gone_and_model_falls_back(opts):
    opts(ai_provider="claude", claude_api_key="sk-old", claude_model="claude-old")
    assert client.get("/api/config/ai").json()["claude_api_key"] == "sk-old"

    opts(ai_provider="claude")
    shared = client.get("/api/config/ai").json()
    assert shared["claude_api_key"] == ""
    assert shared["claude_model"] == ai_client.DEFAULT_MODELS["claude"]
    assert not ai_client.is_configured(_cfg())


def test_emptied_provider_falls_back_to_gemini(opts):
    opts(ai_provider="claude")
    opts(ai_provider="")
    assert _cfg()["provider"] == "gemini"
