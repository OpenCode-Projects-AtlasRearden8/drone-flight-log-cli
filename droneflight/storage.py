from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Iterable

from .models import Flight

DEFAULT_FILENAME = "flights.json"


def default_data_path() -> Path:
    override = os.environ.get("DRONEFLIGHT_DATA")
    if override:
        return Path(override).expanduser()
    return Path.home() / ".droneflight" / DEFAULT_FILENAME


class FlightStore:
    def __init__(self, path: str | Path | None = None):
        self.path = Path(path).expanduser() if path else default_data_path()

    def load(self) -> list[Flight]:
        if not self.path.exists():
            return []
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ValueError(f"{self.path} is not valid JSON: {exc}") from exc
        records = raw.get("flights", []) if isinstance(raw, dict) else raw
        if not isinstance(records, list):
            raise ValueError(f"{self.path} does not contain a flights list")
        return [Flight.from_dict(record) for record in records]

    def save(self, flights: Iterable[Flight]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"version": 1, "flights": [flight.to_dict() for flight in flights]}
        temp_path = self.path.with_suffix(self.path.suffix + ".tmp")
        temp_path.write_text(
            json.dumps(payload, indent=2, sort_keys=False) + "\n",
            encoding="utf-8",
        )
        temp_path.replace(self.path)

    def add(self, flight: Flight) -> Flight:
        flights = self.load()
        flights.append(flight)
        self.save(flights)
        return flight

    def get(self, flight_id: str) -> Flight:
        wanted = flight_id.strip().lower()
        for flight in self.load():
            if flight.id.lower() == wanted:
                return flight
        raise KeyError(f"no flight with id {flight_id!r}")

    def replace(self, flight: Flight) -> Flight:
        flights = self.load()
        for index, existing in enumerate(flights):
            if existing.id == flight.id:
                flights[index] = flight
                self.save(flights)
                return flight
        raise KeyError(f"no flight with id {flight.id!r}")

    def delete(self, flight_id: str) -> Flight:
        wanted = flight_id.strip().lower()
        flights = self.load()
        for index, existing in enumerate(flights):
            if existing.id.lower() == wanted:
                removed = flights.pop(index)
                self.save(flights)
                return removed
        raise KeyError(f"no flight with id {flight_id!r}")
