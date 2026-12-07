# Status

## What was built

A complete, local-first Python CLI named `droneflight` for recreational and Part 107 drone pilots.

- `droneflight add` records date, location, duration, aircraft, battery pack, cumulative battery cycles, conditions, incidents, and notes.
- `droneflight list` shows recent flights.
- `droneflight summary` totals flights and hours overall and by aircraft, battery, and year.
- `droneflight batteries` groups packs, tracks the highest logged cycle count, and flags `OK`, `SOON`, or `RETIRE` against a configurable threshold (default 200).
- `droneflight export` writes CSV or Markdown, or streams to stdout with `--output -`.
- `droneflight draft-notes` optionally drafts a factual log entry through a local Ollama or any OpenAI-compatible endpoint, with optional `--save`.
- Flights are stored atomically in a plain JSON file, by default `~/.droneflight/flights.json`, overridable with `--data` or `DRONEFLIGHT_DATA`.
- Includes `README.md`, `idea.md`, MIT `LICENSE`, `.gitignore`, and an offline `pytest` suite.

## How to run

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -e .
droneflight --help
droneflight add --date 2026-05-14 --location "Riverside Park" --duration 18 --aircraft "DJI Mini 3 Pro" --battery M3P-2 --cycles 42 --conditions "Clear, 4 mph wind"
droneflight summary
droneflight batteries
droneflight export --format csv --output flight-log.csv
```

Run tests:

```bash
python3 -m pytest
```

Windows activation is `.venv\Scripts\activate`.

## Verification results

- `python3 -m pytest`: 58 tests passed offline.
- `python3 -m compileall -q droneflight`: passed.
- Editable install in a throwaway virtual environment: passed; `droneflight 0.1.0` and `--help` worked.
- Manual end-to-end run on a temporary data file: add, add with incident, list, summary, batteries (including `RETIRE` flag), Markdown stdout export, and CSV file export all produced expected output.
- No API keys, secrets, personal data, or `.github/workflows` files were added.

## Known gaps

- Flight entry is manual; it does not import DJI TXT logs or Airdata exports.
- The 200-cycle retirement threshold is a conservative planning default, not a legal or airworthiness rule.
- `draft-notes` was tested with a mocked transport only; live quality depends on the chosen local model and prompt.
- No cloud sync, multi-user support, weather lookup, airspace lookup, PDF export, or GUI.
- Summary and export are intentionally simple; no date-range filters beyond `--year`.
- This is an educational record-keeping tool, not legal, insurance, airworthiness, or safety advice. Pilots must verify local rules and manufacturer guidance.
