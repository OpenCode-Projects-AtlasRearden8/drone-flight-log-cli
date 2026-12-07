import csv
import io

import pytest

from droneflight.export import export, to_csv, to_markdown
from droneflight.models import Flight


def make_flight(**overrides):
    data = {
        "id": "abcd1234",
        "date": "2026-02-03",
        "location": "Dock | East",
        "duration_min": 75,
        "aircraft": "Mavic 3",
        "battery": "M3-1",
        "battery_cycles": 88,
        "conditions": "Windy\nlight rain",
        "incident": "None",
        "notes": "Client: Harbor Co.",
    }
    data.update(overrides)
    return Flight.create(**data)


def test_csv_has_header_and_row():
    content = to_csv([make_flight()])
    rows = list(csv.reader(io.StringIO(content)))
    assert rows[0][0] == "id"
    assert rows[0][4] == "duration_hm"
    assert rows[1][0] == "abcd1234"
    assert rows[1][3] == "75"
    assert rows[1][4] == "1h 15m"
    assert rows[1][8] == "Windy\nlight rain"


def test_markdown_escapes_pipes_and_newlines():
    content = to_markdown([make_flight()])
    assert content.startswith("# Drone Flight Log")
    assert "Flights: 1" in content
    assert "Total time: 1h 15m" in content
    assert "Dock \\| East" in content
    assert "Windy<br>light rain" in content


def test_export_writes_file(tmp_path):
    target = tmp_path / "nested" / "log.csv"
    result = export([make_flight()], "csv", target)
    assert result == str(target)
    assert target.read_text(encoding="utf-8").startswith("id,date,location")


def test_export_to_stdout_returns_content(tmp_path):
    content = export([make_flight()], "md", "-")
    assert "# Drone Flight Log" in content


def test_export_rejects_unknown_format(tmp_path):
    with pytest.raises(ValueError):
        export([], "xlsx", tmp_path / "log.xlsx")


def test_export_empty_csv():
    rows = list(csv.reader(io.StringIO(to_csv([]))))
    assert rows[0][0] == "id"
    assert len(rows) == 1
