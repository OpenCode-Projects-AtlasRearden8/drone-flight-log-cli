# droneflight

A small, offline command-line flight log for recreational and Part 107 drone pilots. If your current logbook is a notes app, a paper pad, or a spreadsheet you rebuild every tax season, this replaces that with one command per flight, automatic hours totals, battery-cycle retirement flags, and clean CSV or Markdown exports.

No account, no cloud, no telemetry, and no API key required. Your records stay in one plain JSON file you own.

Built by [Asdale Dynamics, LLC](https://dylanasdale.github.io) for pilots who would rather fly than fight a spreadsheet.

## What it does

- Records date, location, duration, aircraft, battery pack, cumulative battery cycles, conditions, incidents, and freeform notes.
- Summarizes flights and hours overall and by aircraft, battery, and year.
- Tracks the highest logged cycle count for each pack and flags it `OK`, `SOON`, or `RETIRE`.
- Exports a clean CSV or Markdown table for clients, insurance, or your own records.
- Shows or deletes a record without opening the JSON by hand.
- Optionally drafts a factual flight-note narrative with a local Ollama model or any OpenAI-compatible endpoint.
- Writes atomically to `~/.droneflight/flights.json` by default, so an interrupted save does not corrupt the log.

## Requirements

- Python 3.10 or newer.
- pytest only if you want to run the test suite.
- Ollama only if you want the optional note drafting.

## Install

From the project folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -e ".[test]"
```

On Windows, activate with:

```bat
.venv\Scripts\activate
```

The `[test]` extra installs pytest. If you only want the CLI, `python3 -m pip install -e .` is enough.

You can also run the tool without installing it, from the project root:

```bash
python3 -m droneflight --help
```

## Usage

Log a flight:

```bash
droneflight add --date 2026-05-14 --location "Riverside Park" --duration 18 --aircraft "DJI Mini 3 Pro" --battery M3P-2 --cycles 42 --conditions "Clear, 4 mph wind" --notes "Roof inspection for client"
```

Log a flight with an incident:

```bash
droneflight add --date 2026-05-15 --location "Harbor Point" --duration 22 --aircraft "DJI Mini 3 Pro" --battery M3P-1 --cycles 43 --conditions "Overcast, 8 mph wind" --incident "Brief signal loss at 300 ft, recovered automatically"
```

List recent flights:

```bash
droneflight list --limit 10
```

Show every field for the most recent flight:

```bash
droneflight show --last
```

You can also pass any ID printed by `droneflight list`:

```bash
droneflight list
```

Show hours, grouped by aircraft, battery, and year:

```bash
droneflight summary
```

Show one year only:

```bash
droneflight summary --year 2026
```

Check battery cycles and retirement status:

```bash
droneflight batteries
```

Use a different retirement threshold:

```bash
droneflight batteries --threshold 250
```

Export CSV:

```bash
droneflight export --format csv --output flight-log.csv
```

Export Markdown:

```bash
droneflight export --format md --output flight-log.md
```

Print an export to the terminal instead of a file:

```bash
droneflight export --format md --output -
```

Draft notes with a local Ollama model:

```bash
ollama serve
ollama pull llama3.2
droneflight draft-notes --last
```

Save the drafted text to that flight's notes:

```bash
droneflight draft-notes --last --save
```

Point at any OpenAI-compatible server. Include the `/v1` base path:

```bash
droneflight draft-notes --last --base-url http://localhost:1234/v1 --model llama3.2
```

Delete the most recent flight (asks for confirmation unless `--yes` is passed):

```bash
droneflight delete --last
```

Delete non-interactively:

```bash
droneflight delete --last --yes
```

### Custom data file

By default flights are saved to `~/.droneflight/flights.json`. Override it globally or per command:

```bash
droneflight --data ./my-flights.json list
droneflight list --data ./my-flights.json
```

Or set an environment variable:

```bash
export DRONEFLIGHT_DATA="$HOME/Documents/drone-flights.json"
```

## Data format

The file is ordinary JSON with a version marker and a list of flights:

```json
{
  "version": 1,
  "flights": [
    {
      "id": "88dd5152",
      "date": "2026-05-14",
      "location": "Riverside Park",
      "duration_min": 18,
      "aircraft": "DJI Mini 3 Pro",
      "battery": "M3P-2",
      "battery_cycles": 42,
      "conditions": "Clear, 4 mph wind",
      "incident": "",
      "notes": "Roof inspection for client"
    }
  ]
}
```

IDs are short random hex strings. Battery IDs are stored uppercase. You can back up or move the file freely; there is no database.

### CSV columns

`id, date, location, duration_min, duration_hm, aircraft, battery, battery_cycles, conditions, incident, notes`

The Markdown export contains the same fields in a table with totals at the top.

## Battery retirement

LiPo packs degrade with charge cycles. The default flag point is 200 cycles, which is a conservative planning number, not an airworthiness rule. Every flight records the pack's cumulative cycle count, and `droneflight batteries` uses the highest count seen for that pack:

- `OK` below 90% of the threshold
- `SOON` at or above 90% but below the threshold
- `RETIRE` at or above the threshold

Use `--threshold` to match your battery manufacturer's guidance and your own risk tolerance. If you replace a pack, give the new one a new battery ID so its history starts clean.

## Optional model configuration

No key is needed for Ollama. If you use a hosted OpenAI-compatible endpoint that requires a key, export it in your shell. The tool reads `OPENAI_API_KEY` at runtime and never writes it to disk.

```bash
read -rsp "API key: " OPENAI_API_KEY
export OPENAI_API_KEY
export DRONEFLIGHT_LLM_BASE="http://localhost:11434/v1"
export DRONEFLIGHT_LLM_MODEL="llama3.2"
```

Only set `OPENAI_API_KEY` when you trust the endpoint in `--base-url` or `DRONEFLIGHT_LLM_BASE`. `draft-notes` sends the flight fields you logged (date, location, duration, aircraft, battery, conditions, incident, and notes) to that endpoint. Nothing is sent anywhere unless you run `draft-notes`, and Ollama keeps that traffic on your machine.

## Privacy and safety

- No telemetry, analytics, accounts, or remote services are used by the core commands.
- The data file is plain JSON on your machine. Protect it like any other personal record.
- The only network call is the optional `draft-notes` request to the endpoint you choose.
- This tool is for education and personal record keeping. It is not legal, airworthiness, insurance, or safety advice.
- You are responsible for following FAA Part 107, local laws, airspace rules, and your aircraft and battery manufacturer's guidance. Verify your own records before relying on them.

## Tests

The suite runs fully offline and does not call Ollama or any network service:

```bash
python3 -m pytest
```

Other verification commands:

```bash
python3 -m compileall -q droneflight
python3 -m droneflight --help
```

## Troubleshooting

**`droneflight: command not found`** — activate the virtual environment, or run `python3 -m droneflight` from the project root.

**`error: externally-managed-environment`** — create and activate a virtual environment as shown in Install. Do not install into the system Python.

**`could not reach http://localhost:11434/v1/chat/completions`** — start Ollama with `ollama serve`, pull the model with `ollama pull llama3.2`, or pass `--base-url` for a server that is already running.

**`is not valid JSON`** — back up the file, then fix the JSON or restore a previous copy. The tool refuses to overwrite a file it cannot parse.

## Project layout

```text
droneflight/
  battery.py   battery cycle grouping and retirement flags
  cli.py       command-line interface
  export.py    CSV and Markdown export
  models.py    Flight record validation
  notes.py     optional OpenAI-compatible note drafting
  storage.py   atomic JSON storage
  summary.py   hours and grouping
tests/         offline pytest suite
```

## Credit

Built by [Asdale Dynamics, LLC](https://dylanasdale.github.io), which publishes beginner-friendly AI education, books, and practical local-first tools.

## License

MIT. See [LICENSE](LICENSE).
