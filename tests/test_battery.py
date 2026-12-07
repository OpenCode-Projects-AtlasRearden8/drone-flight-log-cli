import pytest

from droneflight.battery import battery_statuses
from droneflight.models import Flight


def flight(battery, cycles, minutes=10):
    return Flight.create(
        date="2026-03-01",
        location="Field",
        duration_min=minutes,
        aircraft="Mini 3",
        battery=battery,
        battery_cycles=cycles,
        conditions="Clear",
    )


def test_groups_by_battery_and_uses_highest_cycles():
    statuses = battery_statuses(
        [flight("B1", 10, 5), flight("B1", 25, 7), flight("B2", 190, 9)],
        threshold=200,
    )
    by_name = {status.battery: status for status in statuses}
    assert by_name["B1"].flights == 2
    assert by_name["B1"].latest_cycles == 25
    assert by_name["B1"].total_minutes == 12
    assert by_name["B1"].status == "OK"
    assert by_name["B2"].status == "SOON"


@pytest.mark.parametrize(
    "cycles, expected",
    [(199, "SOON"), (200, "RETIRE"), (250, "RETIRE")],
)
def test_retirement_flags(cycles, expected):
    statuses = battery_statuses([flight("B1", cycles)], threshold=200)
    assert statuses[0].status == expected
    assert statuses[0].retire is (cycles >= 200)


def test_custom_threshold():
    statuses = battery_statuses([flight("B1", 120)], threshold=100)
    assert statuses[0].status == "RETIRE"


def test_empty_input():
    assert battery_statuses([]) == []


def test_rejects_bad_threshold():
    with pytest.raises(ValueError):
        battery_statuses([], threshold=0)
