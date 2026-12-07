# droneflight

A small, offline command-line flight log for recreational and Part 107 drone pilots. Add a flight in one command, see total hours, track battery cycles, get retirement flags, and export CSV or Markdown for clients and records. No account, no cloud, no API keys required.

Built by [Asdale Dynamics, LLC](https://dylanasdale.github.io) for pilots who would rather fly than fight a spreadsheet.

## What it does

- Logs date, location, duration, aircraft, battery pack, cumulative battery cycles, conditions, incidents, and freeform notes.
- Summarizes flights and hours by aircraft, battery, and year.
- Tracks each battery's latest cycle count and flags packs at a retirement threshold.
- Exports a clean CSV or Markdown table.
- Optionally drafts a factual flight-note narrative with a local Ollama model or any OpenAI-compatible endpoint.
- Stores everything in one plain JSON file you own.

## Install

Requires Python 3.10 or newer.

```bash
git clone <your-fork-or-local-path> drone-flight-log-cli
cd drone-flight-log-cli
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -e .
```

On Windows, activate with `.venv\Scripts\activate` instead.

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
droneflight list
droneflight draft-notes <flight-id>
```

Save the drafted text to the flight record:

```bash
droneflight draft-notes <flight-id> --save
```

Point at any OpenAI-compatible server:

```bash
droneflight draft-notes <flight-id> --base-url http://localhost:1234/v1 --model my-model
```

### Data location

By default flights are saved to `~/.droneflight/flights.json`. Override it with a global or per-command option:

```bash
droneflight --data ./my-flights.json list
droneflight list --data ./my-flights.json
```

Or set an environment variable:

```bash
export DRONEFLIGHT_DATA="$HOME/Documents/drone-flights.json"
```

### Optional model configuration

No key is needed for Ollama. If you use a hosted OpenAI-compatible endpoint that requires a key, export it in your shell; the tool reads `OPENAI_API_KEY` at runtime and never writes it to disk.

```bash
export OPENAI_API_KEY="your-key-here"
export DRONEFLIGHT_LLM_BASE="http://localhost:11434/v1"
export DRONEFLIGHT_LLM_MODEL="llama3.2"
```

## Battery retirement

LiPo packs degrade with charge cycles. The default flag point is 200 cycles, which is a conservative planning number, not an airworthiness rule. Every flight records the pack's cumulative cycle count. `droneflight batteries` shows:

- `OK` below 90% of the threshold
- `SOON` at or above 90% but below the threshold
- `RETIRE` at or above the threshold

Use `--threshold` to match your battery manufacturer's guidance and your own risk tolerance.

## Tests

The test suite runs fully offline:

```bash
python3 -m pytest
```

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

## Educational use only

This tool is for education and personal record keeping. It is not legal, airworthiness, insurance, or safety advice. You are responsible for following FAA Part 107, local laws, airspace rules, and your aircraft and battery manufacturer's guidance. Verify your own records before relying on them.

## Credit

Built by [Asdale Dynamics, LLC](https://dylanasdale.github.io), which publishes beginner-friendly AI education, books, and practical local-first tools.

## License

MIT. See [LICENSE](LICENSE).
