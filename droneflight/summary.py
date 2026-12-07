from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

from .models import Flight


def format_minutes(total_minutes: int) -> str:
    hours, minutes = divmod(max(0, int(total_minutes)), 60)
    return f"{hours}h {minutes:02d}m"


@dataclass
class GroupSummary:
    name: str
    flights: int = 0
    minutes: int = 0


@dataclass
class Summary:
    total_flights: int = 0
    total_minutes: int = 0
    by_aircraft: list[GroupSummary] = field(default_factory=list)
    by_battery: list[GroupSummary] = field(default_factory=list)
    by_year: list[GroupSummary] = field(default_factory=list)

    @property
    def total_time(self) -> str:
        return format_minutes(self.total_minutes)

    @property
    def total_hours(self) -> float:
        return round(self.total_minutes / 60, 2)


def _group(flights: Iterable[Flight], key) -> list[GroupSummary]:
    groups: dict[str, GroupSummary] = {}
    for flight in flights:
        name = key(flight)
        group = groups.setdefault(name, GroupSummary(name=name))
        group.flights += 1
        group.minutes += flight.duration_min
    return [groups[name] for name in sorted(groups)]


def summarize(flights: Iterable[Flight], year: int | None = None) -> Summary:
    selected = list(flights)
    if year is not None:
        selected = [flight for flight in selected if flight.date.startswith(f"{year:04d}-")]
    return Summary(
        total_flights=len(selected),
        total_minutes=sum(flight.duration_min for flight in selected),
        by_aircraft=_group(selected, lambda flight: flight.aircraft),
        by_battery=_group(selected, lambda flight: flight.battery),
        by_year=_group(selected, lambda flight: flight.date[:4]),
    )
