from droneflight.models import Flight
from droneflight.summary import format_minutes, summarize


def flight(date, aircraft="Mini 3", battery="B1", minutes=30):
    return Flight.create(
        date=date,
        location="Field",
        duration_min=minutes,
        aircraft=aircraft,
        battery=battery,
        battery_cycles=5,
        conditions="Clear",
    )


def test_format_minutes():
    assert format_minutes(0) == "0h 00m"
    assert format_minutes(59) == "0h 59m"
    assert format_minutes(60) == "1h 00m"
    assert format_minutes(125) == "2h 05m"


def test_summarize_totals_and_groups():
    summary = summarize(
        [
            flight("2026-01-01", aircraft="A", battery="B1", minutes=30),
            flight("2026-01-02", aircraft="A", battery="B2", minutes=45),
            flight("2025-12-31", aircraft="B", battery="B1", minutes=15),
        ]
    )
    assert summary.total_flights == 3
    assert summary.total_minutes == 90
    assert summary.total_time == "1h 30m"
    assert summary.total_hours == 1.5
    aircraft = {group.name: group for group in summary.by_aircraft}
    assert aircraft["A"].flights == 2
    assert aircraft["A"].minutes == 75
    batteries = {group.name: group for group in summary.by_battery}
    assert batteries["B1"].flights == 2
    years = [group.name for group in summary.by_year]
    assert years == ["2025", "2026"]


def test_summarize_filters_by_year():
    summary = summarize(
        [flight("2026-01-01"), flight("2025-12-31")],
        year=2026,
    )
    assert summary.total_flights == 1
    assert summary.total_minutes == 30
    assert summary.by_year[0].name == "2026"


def test_summarize_empty():
    summary = summarize([])
    assert summary.total_flights == 0
    assert summary.total_time == "0h 00m"
    assert summary.by_aircraft == []
