# Status

## What was built

A complete, local-first Python CLI named `droneflight` for recreational and Part 107 drone pilots. It replaces a notes app or spreadsheet logbook with one command per flight and one plain JSON file.

- `droneflight add` records date, location, duration, aircraft, battery pack, cumulative battery cycles, conditions, incidents, and notes. Date defaults to today.
- `droneflight list` shows recent flights with ID, date, location, minutes, aircraft, battery, cycles, and an incident marker. `--limit` controls the count.
- `droneflight show` prints every field for one flight, by ID or with `--last`.
- `droneflight delete` removes a flight by ID or `--last`, with a confirmation prompt unless `--yes` is passed.
- `droneflight summary` totals flights and hours overall and by aircraft, battery, and year. `--year` filters to one year.
- `droneflight batteries` groups packs, uses the highest logged cycle count, and flags `OK`, `SOON`, or `RETIRE` against a configurable threshold (default 200).
- `droneflight export` writes CSV or Markdown, or streams to stdout with `--output -`.
- `droneflight draft-notes` optionally drafts a factual log entry through a local Ollama or any OpenAI-compatible endpoint. It accepts an ID or `--last`, and `--save` appends the result to the flight notes.
- Flights are stored atomically in JSON, by default `~/.droneflight/flights.json`, overridable with `--data` or `DRONEFLIGHT_DATA`.
- Includes `README.md`, `idea.md`, MIT `LICENSE`, `.gitignore`, `pyproject.toml`, and an offline `pytest` suite.

## How to run

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -e ".[test]"
droneflight --help
droneflight add --date 2026-05-14 --location "Riverside Park" --duration 18 --aircraft "DJI Mini 3 Pro" --battery M3P-2 --cycles 42 --conditions "Clear, 4 mph wind"
droneflight list
droneflight show --last
droneflight summary
droneflight batteries
droneflight export --format csv --output flight-log.csv
```

Run tests:

```bash
python3 -m pytest
```

No-install alternative from the project root:

```bash
python3 -m droneflight --help
```

Windows activation is `.venv\Scripts\activate`.

## Verification results

- `python3 -m pytest`: 71 tests passed offline. The suite does not call Ollama or any network service.
- `python3 -m compileall -q droneflight`: passed.
- Editable install in a throwaway virtual environment with `pip install -e ".[test]"`: passed; `droneflight 0.1.0` and `--help` worked.
- Wheel build with `pip wheel . --no-deps --no-build-isolation`: passed. The wheel contains the package, console-script entry point, and `LICENSE`.
- Manual end-to-end run on temporary data: add, add with incident, list, show, summary, batteries (`RETIRE` flag), Markdown stdout export, CSV file export, and delete all produced expected output.
- README has a Usage section with copy-paste commands, including `--last` examples that need no invented IDs.
- LICENSE copyright line is exactly `Copyright (c) 2026 Asdale Dynamics, LLC`; README credits Asdale Dynamics, LLC.
- No API keys, secrets, personal data, or `.github/workflows` files were added.

## Known gaps

- Flight entry is manual; it does not import DJI TXT logs, Airdata exports, or notes-app files.
- There is no in-place `edit` command. Correct a record by deleting it and adding it again, or by editing the JSON file.
- The 200-cycle retirement threshold is a conservative planning default, not a legal or airworthiness rule.
- `draft-notes` was tested with a mocked transport only; live quality depends on the chosen local model, prompt, and endpoint.
- No cloud sync, multi-user support, weather lookup, airspace lookup, PDF export, or GUI.
- Summary and export are intentionally simple; date filtering is limited to `--year`.
- This is an educational record-keeping tool, not legal, insurance, airworthiness, or safety advice. Pilots must verify local rules and manufacturer guidance.
