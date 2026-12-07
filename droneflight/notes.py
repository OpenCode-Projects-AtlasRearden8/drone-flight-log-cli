from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any, Callable

from .models import Flight
from .summary import format_minutes

DEFAULT_BASE_URL = "http://localhost:11434/v1"
DEFAULT_MODEL = "llama3.2"

Transport = Callable[[str, dict[str, Any], str | None, float], dict[str, Any]]


def build_prompt(flight: Flight) -> str:
    incident = flight.incident or "None reported"
    notes = flight.notes or "None"
    return (
        "Write a concise, factual flight-log entry for the drone flight below. "
        "Use plain past tense, two short paragraphs at most, and do not invent details, "
        "airspace clearances, or medical or legal advice. Mention conditions and any incident. "
        "End with no signature.\n\n"
        f"Date: {flight.date}\n"
        f"Location: {flight.location}\n"
        f"Duration: {format_minutes(flight.duration_min)}\n"
        f"Aircraft: {flight.aircraft}\n"
        f"Battery: {flight.battery} at {flight.battery_cycles} cycles\n"
        f"Conditions: {flight.conditions}\n"
        f"Incident: {incident}\n"
        f"Pilot notes: {notes}\n"
    )


def _post_json(
    url: str,
    payload: dict[str, Any],
    api_key: str | None,
    timeout: float,
) -> dict[str, Any]:
    body = json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    request = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"endpoint returned HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(
            f"could not reach {url}: {exc.reason}. Is Ollama running? "
            "Start it with 'ollama serve' or pass --base-url."
        ) from exc
    except json.JSONDecodeError as exc:
        raise RuntimeError("endpoint returned a response that was not JSON") from exc


def draft_flight_notes(
    flight: Flight,
    *,
    base_url: str = DEFAULT_BASE_URL,
    model: str = DEFAULT_MODEL,
    api_key: str | None = None,
    timeout: float = 60.0,
    transport: Transport | None = None,
) -> str:
    if not base_url.strip():
        raise ValueError("base URL is required")
    if not model.strip():
        raise ValueError("model is required")
    url = base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": model,
        "temperature": 0.4,
        "messages": [
            {
                "role": "system",
                "content": "You write short, factual drone flight log entries.",
            },
            {"role": "user", "content": build_prompt(flight)},
        ],
    }
    key = api_key if api_key is not None else os.environ.get("OPENAI_API_KEY")
    send = transport or _post_json
    data = send(url, payload, key, timeout)
    try:
        content = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError("endpoint response did not contain a message") from exc
    text = str(content).strip()
    if not text:
        raise RuntimeError("endpoint returned an empty message")
    return text
