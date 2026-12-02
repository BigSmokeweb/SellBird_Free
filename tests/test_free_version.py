"""Tests for the zero-subscription / zero-API-key free providers."""

import httpx
import pytest

from sellbird.brain import Brain
from sellbird.collectors.discover import PROVIDERS, DiscoveryQuery, DuckDuckGo
from sellbird.config import BrainConfig, load_brain_config


class _DummyState:
    async def set_setting(self, key, value):
        pass

    async def get_usage_today(self, provider=None):
        return 0


def test_duckduckgo_provider_registered():
    assert "duckduckgo" in PROVIDERS
    p = PROVIDERS["duckduckgo"]
    assert isinstance(p, DuckDuckGo)
    assert p.env_keys == ()
    assert p.cost_note == "free"


@pytest.mark.asyncio
async def test_duckduckgo_fetch_parses_uddg_links():
    html = """
    <html><body>
      <a class="result__a" href="https://duckduckgo.com/l/?uddg=https%3A%2F%2Fbrightsmile.example.com%2F">
        Bright Smile Dental - Austin, TX
      </a>
      <a class="result__a" href="https://coolhvac.example.org/contact">
        Cool HVAC Services
      </a>
    </body></html>
    """

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text=html)

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as client:
        results = await DuckDuckGo().fetch(
            client, {}, DiscoveryQuery(term="dentist", location="Austin, TX", depth=10)
        )

    assert len(results) == 2
    assert results[0].domain == "brightsmile.example.com"
    assert results[0].provider == "duckduckgo"
    assert results[1].domain == "coolhvac.example.org"


def test_brain_config_accepts_ollama(tmp_path):
    cfg = BrainConfig(provider="ollama", model="qwen2.5:7b")
    assert cfg.provider == "ollama"
    assert cfg.model == "qwen2.5:7b"

    yaml_path = tmp_path / "sellbird.yaml"
    yaml_path.write_text("brain:\n  provider: ollama\n  model: llama3.1:8b\n", encoding="utf-8")
    loaded = load_brain_config(str(yaml_path))
    assert loaded.provider == "ollama"
    assert loaded.model == "llama3.1:8b"


@pytest.mark.asyncio
async def test_brain_ollama_budget_and_think(monkeypatch):
    captured = {}

    class _FakeResp:
        def __init__(self, payload):
            self._payload = payload

        def raise_for_status(self):
            pass

        def json(self):
            return self._payload

    class _FakeAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def get(self, url):
            return _FakeResp({"models": []})

        async def post(self, url, json=None):
            captured["url"] = url
            captured["json"] = json
            return _FakeResp({"message": {"content": '{"ok": true}'}})

    monkeypatch.setattr("sellbird.brain.httpx.AsyncClient", _FakeAsyncClient)

    brain = Brain(_DummyState(), BrainConfig(provider="ollama", model="qwen2.5:7b"))
    assert await brain.is_within_budget() is True
    assert await brain.preflight() == ""

    reply = await brain.think("Say ok", expect_json=True)
    assert reply == '{"ok": true}'
    assert captured["url"].endswith("/api/chat")
    assert captured["json"]["model"] == "qwen2.5:7b"
    assert captured["json"]["format"] == "json"
