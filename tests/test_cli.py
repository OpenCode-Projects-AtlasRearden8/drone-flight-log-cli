import subprocess
import sys

import pytest
from pathlib import Path

from droneflight import cli
from droneflight.storage import FlightStore

ROOT = Path(__file__).resolve().parents[1]


def add_args(data_path, **overrides):
    values = {
        "--date": "2026-05-01",
        "--location": "Riverside Park",
        "--duration": "18",
        "--aircraft": "Mini 3 Pro",
        "--battery": "m3p-2",
        "--cycles": "42",
        "--conditions": "Clear",
    }
    values.update(overrides)
    args = ["--data", str(data_path), "add"]
    for key, value in values.items():
        args.extend([key, value])
    return args


def test_add_then_list_and_summary(tmp_path, capsys):
    data = tmp_path / "flights.json"
    assert cli.main(add_args(data)) == 0
    assert "Logged flight" in capsys.readouterr().out
    assert cli.main(["--data", str(data), "add", "--date", "2026-05-02",
                     "--location", "Dock", "--duration", "42",
                     "--aircraft", "Mavic 3", "--battery", "m3-1",
                     "--cycles", "88", "--conditions", "Windy"]) == 0
    capsys.readouterr()
    assert cli.main(["--data", str(data), "list"]) == 0
    listing = capsys.readouterr().out
    assert "Riverside Park" in listing
    assert "M3P-2" in listing
    assert "M3-1" in listing
    assert cli.main(["--data", str(data), "summary"]) == 0
    summary = capsys.readouterr().out
    assert "Flights: 2" in summary
    assert "Total time: 1h 00m" in summary


def test_list_empty_message(tmp_path, capsys):
    assert cli.main(["--data", str(tmp_path / "none.json"), "list"]) == 0
    assert "No flights logged yet" in capsys.readouterr().out


def test_list_limit(tmp_path, capsys):
    data = tmp_path / "flights.json"
    cli.main(add_args(data, **{"--location": "First"}))
    cli.main(add_args(data, **{"--date": "2026-05-09", "--location": "Second"}))
    capsys.readouterr()
    cli.main(["--data", str(data), "list", "--limit", "1"])
    listing = capsys.readouterr().out
    assert "Second" in listing
    assert "First" not in listing


def test_batteries_reports_retirement(tmp_path, capsys):
    data = tmp_path / "flights.json"
    cli.main(add_args(data, **{"--battery": "pack-a", "--cycles": "150"}))
    cli.main(add_args(data, **{"--battery": "pack-b", "--cycles": "205"}))
    capsys.readouterr()
    assert cli.main(["--data", str(data), "batteries"]) == 0
    output = capsys.readouterr().out
    assert "PACK-A" in output
    assert "PACK-B" in output
    assert "RETIRE" in output
    assert "Retirement due at 200+ cycles: PACK-B" in output


def test_batteries_empty_message(tmp_path, capsys):
    assert cli.main(["--data", str(tmp_path / "none.json"), "batteries"]) == 0
    assert "No batteries logged yet" in capsys.readouterr().out


def test_export_writes_file(tmp_path, capsys):
    data = tmp_path / "flights.json"
    target = tmp_path / "out" / "log.csv"
    cli.main(add_args(data))
    capsys.readouterr()
    assert cli.main(["--data", str(data), "export", "--output", str(target)]) == 0
    assert target.exists()
    assert target.read_text(encoding="utf-8").startswith("id,date,location")
    assert "Wrote 1 flights" in capsys.readouterr().out


def test_export_stdout(tmp_path, capsys):
    data = tmp_path / "flights.json"
    cli.main(add_args(data))
    capsys.readouterr()
    assert cli.main(["--data", str(data), "export", "--format", "md", "--output", "-"]) == 0
    assert "# Drone Flight Log" in capsys.readouterr().out


def test_draft_notes_and_save(tmp_path, capsys, monkeypatch):
    data = tmp_path / "flights.json"
    cli.main(add_args(data))
    flight = FlightStore(data).load()[0]
    capsys.readouterr()

    def fake_draft(flight, **kwargs):
        assert kwargs["base_url"].startswith("http://localhost")
        return "Drafted log entry."

    monkeypatch.setattr(cli, "draft_flight_notes", fake_draft)
    assert cli.main(["--data", str(data), "draft-notes", flight.id, "--save"]) == 0
    output = capsys.readouterr().out
    assert "Drafted log entry." in output
    assert "Saved notes" in output
    assert FlightStore(data).get(flight.id).notes == "Drafted log entry."


def test_missing_flight_returns_error(tmp_path, capsys):
    code = cli.main(["--data", str(tmp_path / "flights.json"), "draft-notes", "nope"])
    assert code == 1
    assert "error:" in capsys.readouterr().err


def test_data_option_after_subcommand(tmp_path, capsys):
    data = tmp_path / "flights.json"
    args = ["add", "--data", str(data), "--date", "2026-05-01",
            "--location", "Field", "--duration", "10",
            "--aircraft", "Mini 3", "--battery", "b1",
            "--cycles", "1", "--conditions", "Clear"]
    assert cli.main(args) == 0
    assert data.exists()


def test_invalid_duration_returns_error(tmp_path, capsys):
    data = tmp_path / "flights.json"
    assert cli.main(add_args(data, **{"--duration": "0"})) == 1
    assert "duration" in capsys.readouterr().err


def test_module_entrypoint(tmp_path):
    data = tmp_path / "flights.json"
    result = subprocess.run(
        [sys.executable, "-m", "droneflight", "--data", str(data), "add",
         "--date", "2026-05-01", "--location", "Field", "--duration", "10",
         "--aircraft", "Mini 3", "--battery", "b1", "--cycles", "1",
         "--conditions", "Clear"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
    assert "Logged flight" in result.stdout


def test_show_prints_all_fields(tmp_path, capsys):
    data = tmp_path / "flights.json"
    cli.main(add_args(data, **{"--notes": "Client roof job", "--incident": "None"}))
    flight = FlightStore(data).load()[0]
    capsys.readouterr()
    assert cli.main(["--data", str(data), "show", flight.id]) == 0
    output = capsys.readouterr().out
    assert "ID: " + flight.id in output
    assert "Riverside Park" in output
    assert "Battery cycles: 42" in output
    assert "Client roof job" in output
    assert "Incident: None" in output


def test_delete_with_yes(tmp_path, capsys):
    data = tmp_path / "flights.json"
    cli.main(add_args(data))
    flight = FlightStore(data).load()[0]
    capsys.readouterr()
    assert cli.main(["--data", str(data), "delete", flight.id, "--yes"]) == 0
    assert "Deleted flight" in capsys.readouterr().out
    assert FlightStore(data).load() == []


def test_delete_requires_yes_when_not_interactive(tmp_path, capsys):
    data = tmp_path / "flights.json"
    cli.main(add_args(data))
    flight = FlightStore(data).load()[0]
    capsys.readouterr()
    assert cli.main(["--data", str(data), "delete", flight.id]) == 1
    assert "--yes" in capsys.readouterr().err
    assert len(FlightStore(data).load()) == 1


def test_invalid_limit_is_rejected(tmp_path):
    with pytest.raises(SystemExit):
        cli.main(["--data", str(tmp_path / "flights.json"), "list", "--limit", "0"])


def test_draft_notes_save_appends_to_existing_notes(tmp_path, capsys, monkeypatch):
    data = tmp_path / "flights.json"
    cli.main(add_args(data, **{"--notes": "Existing note"}))
    flight = FlightStore(data).load()[0]
    capsys.readouterr()
    monkeypatch.setattr(cli, "draft_flight_notes", lambda flight, **kwargs: "New note")
    assert cli.main(["--data", str(data), "draft-notes", flight.id, "--save"]) == 0
    assert FlightStore(data).get(flight.id).notes == "Existing note\n\nNew note"


def test_show_and_draft_last(tmp_path, capsys, monkeypatch):
    data = tmp_path / "flights.json"
    cli.main(add_args(data, **{"--date": "2026-05-01", "--location": "Older"}))
    cli.main(add_args(data, **{"--date": "2026-05-02", "--location": "Newest"}))
    capsys.readouterr()
    assert cli.main(["--data", str(data), "show", "--last"]) == 0
    assert "Newest" in capsys.readouterr().out
    monkeypatch.setattr(cli, "draft_flight_notes", lambda flight, **kwargs: "Latest note")
    assert cli.main(["--data", str(data), "draft-notes", "--last"]) == 0
    assert "Latest note" in capsys.readouterr().out


def test_delete_last(tmp_path, capsys):
    data = tmp_path / "flights.json"
    cli.main(add_args(data, **{"--date": "2026-05-01", "--location": "Older"}))
    cli.main(add_args(data, **{"--date": "2026-05-02", "--location": "Newest"}))
    capsys.readouterr()
    assert cli.main(["--data", str(data), "delete", "--last", "--yes"]) == 0
    remaining = FlightStore(data).load()
    assert [flight.location for flight in remaining] == ["Older"]


def test_show_requires_id_or_last(tmp_path, capsys):
    assert cli.main(["--data", str(tmp_path / "flights.json"), "show"]) == 1
    assert "provide a flight id" in capsys.readouterr().err


def test_draft_last_with_no_flights(tmp_path, capsys):
    assert cli.main(["--data", str(tmp_path / "flights.json"), "draft-notes", "--last"]) == 1
    assert "no flights logged yet" in capsys.readouterr().err
