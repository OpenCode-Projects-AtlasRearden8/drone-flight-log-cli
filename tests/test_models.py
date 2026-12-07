import pytest

from droneflight.models import Flight


def make_flight(**overrides):
    data = {
        "date": "2026-05-14",
        "location": "  Riverside Park  ",
        "duration_min": 18,
        "aircraft": " DJI Mini 3 Pro ",
        "battery": " m3p-2 ",
        "battery_cycles": 42,
        "conditions": "Clear, 4 mph wind",
        "incident": "",
        "notes": "",
    }
    data.update(overrides)
    return Flight.create(**data)


def test_create_normalizes_fields():
    flight = make_flight()
    assert flight.location == "Riverside Park"
    assert flight.aircraft == "DJI Mini 3 Pro"
    assert flight.battery == "M3P-2"
    assert flight.duration_min == 18
    assert flight.hours == 0.3
    assert len(flight.id) == 8


def test_create_accepts_iso_date():
    flight = make_flight(date="2026-01-02")
    assert flight.date == "2026-01-02"


@pytest.mark.parametrize(
    "field, value, message",
    [
        ("date", "05/14/2026", "date"),
        ("duration_min", 0, "duration"),
        ("duration_min", "abc", "duration"),
        ("battery_cycles", -1, "cycles"),
        ("duration_min", 18.5, "whole number"),
        ("battery_cycles", 2.5, "whole number"),
        ("location", "  ", "location"),
        ("aircraft", "", "aircraft"),
        ("battery", "", "battery"),
        ("conditions", "", "conditions"),
    ],
)
def test_create_rejects_bad_values(field, value, message):
    with pytest.raises(ValueError, match=message):
        make_flight(**{field: value})


def test_round_trip_dict_keeps_id():
    flight = make_flight(id="abcd1234")
    restored = Flight.from_dict(flight.to_dict())
    assert restored == flight


def test_from_dict_ignores_unknown_keys_and_generates_id():
    flight = Flight.from_dict(
        {
            "date": "2026-06-01",
            "location": "North Field",
            "duration_min": 9,
            "aircraft": "Mavic 3",
            "battery": "m3-1",
            "battery_cycles": 7,
            "conditions": "Overcast",
            "unexpected": "ignored",
        }
    )
    assert flight.battery == "M3-1"
    assert flight.incident == ""
    assert len(flight.id) == 8
