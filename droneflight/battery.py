from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from .models import Flight

DEFAULT_RETIREMENT_CYCLES = 200


@dataclass
class BatteryStatus:
    battery: str
    flights: int
    latest_cycles: int
    total_minutes: int
    threshold: int

    @property
    def retire(self) -> bool:
        return self.latest_cycles >= self.threshold

    @property
    def status(self) -> str:
        if self.retire:
            return "RETIRE"
        if self.latest_cycles >= int(self.threshold * 0.9):
            return "SOON"
        return "OK"


def battery_statuses(
    flights: Iterable[Flight],
    threshold: int = DEFAULT_RETIREMENT_CYCLES,
) -> list[BatteryStatus]:
    if threshold <= 0:
        raise ValueError("retirement threshold must be greater than zero")
    grouped: dict[str, dict[str, int]] = {}
    for flight in flights:
        entry = grouped.setdefault(
            flight.battery,
            {"flights": 0, "latest_cycles": 0, "total_minutes": 0},
        )
        entry["flights"] += 1
        entry["total_minutes"] += flight.duration_min
        entry["latest_cycles"] = max(entry["latest_cycles"], flight.battery_cycles)
    return [
        BatteryStatus(
            battery=name,
            flights=data["flights"],
            latest_cycles=data["latest_cycles"],
            total_minutes=data["total_minutes"],
            threshold=threshold,
        )
        for name, data in sorted(grouped.items())
    ]
