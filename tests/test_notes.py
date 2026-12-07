import json

import pytest

from droneflight import notes
from droneflight.models import Flight
from droneflight.notes import build_prompt, draft_flight_notes


def make_flight():
    return Flight.create(
        id="abcd1234",
        date="2026-07-09",
        location="Harbor Point",
        duration_min=22,
        aircraft="Mini 3 Pro",
        battery="M3P-1",
        battery_cycles=101,
        conditions="Clear, 6 mph wind",
        incident="Brief signal loss, recovered",
        notes="Roof inspection",
    )


def test_prompt_contains_flight_details():
    prompt = build_prompt(make_flight())
    assert "2026-07-09" in prompt
    assert "Harbor Point" in prompt
    assert "0h 22m" in prompt
    assert "Mini 3 Pro" in prompt
    assert "M3P-1" in prompt
    assert "Brief signal loss" in prompt
    assert "Roof inspection" in prompt
    assert "do not invent" in prompt


def test_draft_notes_uses_transport_and_defaults():
    captured = {}

    def fake_transport(url, payload, api_key, timeout):
        captured["url"] = url
        captured["payload"] = payload
        captured["api_key"] = api_key
        captured["timeout"] = timeout
        return {"choices": [{"message": {"content": "  A calm flight.  "}}]}

    result = draft_flight_notes(
        make_flight(),
        base_url="http://localhost:11434/v1/",
        model="llama3.2",
        timeout=5,
        transport=fake_transport,
    )
    assert result == "A calm flight."
    assert captured["url"] == "http://localhost:11434/v1/chat/completions"
    assert captured["payload"]["model"] == "llama3.2"
    assert captured["api_key"] is None
    assert captured["timeout"] == 5
    assert "Harbor Point" in captured["payload"]["messages"][1]["content"]


def test_draft_notes_reads_api_key_from_environment(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    captured = {}

    def fake_transport(url, payload, api_key, timeout):
        captured["api_key"] = api_key
        return {"choices": [{"message": {"content": "ok"}}]}

    draft_flight_notes(make_flight(), transport=fake_transport)
    assert captured["api_key"] == "test-key"


def test_draft_notes_rejects_missing_choices():
    def fake_transport(url, payload, api_key, timeout):
        return {"error": "bad"}

    with pytest.raises(RuntimeError, match="did not contain a message"):
        draft_flight_notes(make_flight(), transport=fake_transport)


def test_draft_notes_rejects_empty_content():
    def fake_transport(url, payload, api_key, timeout):
        return {"choices": [{"message": {"content": "   "}}]}

    with pytest.raises(RuntimeError, match="empty message"):
        draft_flight_notes(make_flight(), transport=fake_transport)


def test_draft_notes_requires_base_url_and_model():
    with pytest.raises(ValueError):
        draft_flight_notes(make_flight(), base_url="  ")
    with pytest.raises(ValueError):
        draft_flight_notes(make_flight(), model="")


def test_post_json_success(monkeypatch):
    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return json.dumps({"choices": [{"message": {"content": "hi"}}]}).encode()

    sent = {}

    def fake_urlopen(request, timeout):
        sent["url"] = request.full_url
        sent["auth"] = request.headers.get("Authorization")
        sent["body"] = json.loads(request.data.decode())
        sent["timeout"] = timeout
        return FakeResponse()

    monkeypatch.setattr(notes.urllib.request, "urlopen", fake_urlopen)
    result = notes._post_json("http://example/v1/chat/completions", {"model": "m"}, "k", 9)
    assert result["choices"][0]["message"]["content"] == "hi"
    assert sent["auth"] == "Bearer k"
    assert sent["body"] == {"model": "m"}
    assert sent["timeout"] == 9


def test_post_json_reports_connection_error(monkeypatch):
    def fake_urlopen(request, timeout):
        raise notes.urllib.error.URLError("refused")

    monkeypatch.setattr(notes.urllib.request, "urlopen", fake_urlopen)
    with pytest.raises(RuntimeError, match="Is Ollama running"):
        notes._post_json("http://localhost:11434/v1/chat/completions", {}, None, 5)
