import json

import pytest

from droneflight.models import Flight
from droneflight.storage import FlightStore, default_data_path


def make_flight(flight_id="aaaa1111", date="2026-04-01", battery="B1"):
    return Flight.create(
        id=flight_id,
        date=date,
        location="Test Field",
        duration_min=12,
        aircraft="Mini 3",
        battery=battery,
        battery_cycles=10,
        conditions="Clear",
    )


def test_missing_file_loads_empty(tmp_path):
    store = FlightStore(tmp_path / "nested" / "flights.json")
    assert store.load() == []


def test_add_and_load_round_trip(tmp_path):
    store = FlightStore(tmp_path / "flights.json")
    first = make_flight("aaaa1111")
    second = make_flight("bbbb2222", date="2026-04-02", battery="B2")
    store.add(first)
    store.add(second)
    flights = store.load()
    assert [flight.id for flight in flights] == ["aaaa1111", "bbbb2222"]
    payload = json.loads(store.path.read_text(encoding="utf-8"))
    assert payload["version"] == 1
    assert len(payload["flights"]) == 2


def test_get_is_case_insensitive_and_missing_raises(tmp_path):
    store = FlightStore(tmp_path / "flights.json")
    store.add(make_flight("abcd1234"))
    assert store.get("ABCD1234").id == "abcd1234"
    with pytest.raises(KeyError):
        store.get("nope")


def test_replace_updates_existing_flight(tmp_path):
    store = FlightStore(tmp_path / "flights.json")
    flight = make_flight("abcd1234")
    store.add(flight)
    flight.notes = "Updated note"
    store.replace(flight)
    assert store.get("abcd1234").notes == "Updated note"


def test_replace_missing_raises(tmp_path):
    store = FlightStore(tmp_path / "flights.json")
    with pytest.raises(KeyError):
        store.replace(make_flight("dead0000"))


def test_invalid_json_reports_error(tmp_path):
    path = tmp_path / "flights.json"
    path.write_text("{not json", encoding="utf-8")
    with pytest.raises(ValueError, match="not valid JSON"):
        FlightStore(path).load()


def test_invalid_shape_reports_error(tmp_path):
    path = tmp_path / "flights.json"
    path.write_text(json.dumps({"flights": "nope"}), encoding="utf-8")
    with pytest.raises(ValueError, match="flights list"):
        FlightStore(path).load()


def test_default_data_path_uses_environment(monkeypatch, tmp_path):
    target = tmp_path / "custom.json"
    monkeypatch.setenv("DRONEFLIGHT_DATA", str(target))
    assert default_data_path() == target


def test_default_data_path_falls_back_to_home(monkeypatch, tmp_path):
    monkeypatch.delenv("DRONEFLIGHT_DATA", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    assert default_data_path() == tmp_path / ".droneflight" / "flights.json"


def test_delete_removes_flight(tmp_path):
    store = FlightStore(tmp_path / "flights.json")
    store.add(make_flight("aaaa1111"))
    store.add(make_flight("bbbb2222"))
    removed = store.delete("AAAA1111")
    assert removed.id == "aaaa1111"
    assert [flight.id for flight in store.load()] == ["bbbb2222"]


def test_delete_missing_raises(tmp_path):
    store = FlightStore(tmp_path / "flights.json")
    with pytest.raises(KeyError):
        store.delete("nope")
