from __future__ import annotations

from dataclasses import asdict, dataclass, fields
from datetime import date as date_cls
from typing import Any
import uuid


def _clean_text(value: Any, name: str, required: bool = False) -> str:
    text = str(value if value is not None else "").strip()
    if required and not text:
        raise ValueError(f"{name} is required")
    return text


def _whole_number(value: Any, name: str) -> int:
    if isinstance(value, bool):
        raise ValueError(f"{name} must be a whole number")
    if isinstance(value, float) and not value.is_integer():
        raise ValueError(f"{name} must be a whole number")
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a whole number") from exc


def _clean_duration(value: Any) -> int:
    minutes = _whole_number(value, "duration")
    if minutes <= 0:
        raise ValueError("duration must be greater than zero")
    return minutes


def _clean_cycles(value: Any) -> int:
    cycles = _whole_number(value, "battery cycles")
    if cycles < 0:
        raise ValueError("battery cycles cannot be negative")
    return cycles


def _clean_date(value: Any) -> str:
    text = str(value if value is not None else "").strip()
    try:
        return date_cls.fromisoformat(text).isoformat()
    except ValueError as exc:
        raise ValueError("date must use YYYY-MM-DD format") from exc


@dataclass
class Flight:
    id: str
    date: str
    location: str
    duration_min: int
    aircraft: str
    battery: str
    battery_cycles: int
    conditions: str
    incident: str = ""
    notes: str = ""

    @classmethod
    def create(
        cls,
        *,
        date: Any,
        location: Any,
        duration_min: Any,
        aircraft: Any,
        battery: Any,
        battery_cycles: Any,
        conditions: Any,
        incident: Any = "",
        notes: Any = "",
        id: str | None = None,
    ) -> "Flight":
        return cls(
            id=id or uuid.uuid4().hex[:8],
            date=_clean_date(date),
            location=_clean_text(location, "location", required=True),
            duration_min=_clean_duration(duration_min),
            aircraft=_clean_text(aircraft, "aircraft", required=True),
            battery=_clean_text(battery, "battery", required=True).upper(),
            battery_cycles=_clean_cycles(battery_cycles),
            conditions=_clean_text(conditions, "conditions", required=True),
            incident=_clean_text(incident, "incident"),
            notes=_clean_text(notes, "notes"),
        )

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Flight":
        allowed = {field.name for field in fields(cls)}
        cleaned = {key: value for key, value in data.items() if key in allowed}
        return cls.create(**cleaned)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @property
    def hours(self) -> float:
        return round(self.duration_min / 60, 2)
