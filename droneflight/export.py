from __future__ import annotations

import csv
import io
from pathlib import Path
from typing import Iterable

from .models import Flight
from .summary import format_minutes

COLUMNS = [
    "id",
    "date",
    "location",
    "duration_min",
    "duration_hm",
    "aircraft",
    "battery",
    "battery_cycles",
    "conditions",
    "incident",
    "notes",
]


def _row(flight: Flight) -> list[str]:
    return [
        flight.id,
        flight.date,
        flight.location,
        str(flight.duration_min),
        format_minutes(flight.duration_min),
        flight.aircraft,
        flight.battery,
        str(flight.battery_cycles),
        flight.conditions,
        flight.incident,
        flight.notes,
    ]


def to_csv(flights: Iterable[Flight]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(COLUMNS)
    for flight in flights:
        writer.writerow(_row(flight))
    return buffer.getvalue()


def _md_cell(value: str) -> str:
    return value.replace("\\", "\\\\").replace("|", "\\|").replace("\n", "<br>")


def to_markdown(flights: Iterable[Flight], title: str = "Drone Flight Log") -> str:
    rows = list(flights)
    total_minutes = sum(flight.duration_min for flight in rows)
    lines = [
        f"# {title}",
        "",
        f"- Flights: {len(rows)}",
        f"- Total time: {format_minutes(total_minutes)}",
        "",
        "| Date | Location | Duration | Aircraft | Battery | Cycles | Conditions | Incident | Notes |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for flight in rows:
        cells = [
            flight.date,
            flight.location,
            format_minutes(flight.duration_min),
            flight.aircraft,
            flight.battery,
            str(flight.battery_cycles),
            flight.conditions,
            flight.incident,
            flight.notes,
        ]
        lines.append("| " + " | ".join(_md_cell(cell) for cell in cells) + " |")
    return "\n".join(lines) + "\n"


def export(flights: Iterable[Flight], fmt: str, output: str | Path) -> str:
    rows = list(flights)
    normalized = fmt.lower()
    if normalized == "csv":
        content = to_csv(rows)
    elif normalized in {"md", "markdown"}:
        content = to_markdown(rows)
    else:
        raise ValueError(f"unsupported export format {fmt!r}")
    if str(output) == "-":
        return content
    path = Path(output).expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return str(path)
