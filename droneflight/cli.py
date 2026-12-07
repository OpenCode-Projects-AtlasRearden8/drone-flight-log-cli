from __future__ import annotations

import argparse
import os
import sys
from datetime import date as date_cls
from pathlib import Path

from . import __version__
from .battery import DEFAULT_RETIREMENT_CYCLES, battery_statuses
from .export import export
from .models import Flight
from .notes import DEFAULT_BASE_URL, DEFAULT_MODEL, draft_flight_notes
from .storage import FlightStore, default_data_path
from .summary import format_minutes, summarize


def _add_data_option(parser: argparse.ArgumentParser, *, suppress: bool = False) -> None:
    kwargs = {
        "help": "Path to the flights JSON file (default: ~/.droneflight/flights.json)",
    }
    if suppress:
        kwargs["default"] = argparse.SUPPRESS
    parser.add_argument("--data", **kwargs)


def _store(args: argparse.Namespace) -> FlightStore:
    path = getattr(args, "data", None) or default_data_path()
    return FlightStore(path)


def _resolve_flight(store: FlightStore, flight_id: str | None, last: bool) -> Flight:
    if last:
        flights = store.load()
        if not flights:
            raise ValueError("no flights logged yet")
        latest = flights[0]
        for flight in flights[1:]:
            if flight.date >= latest.date:
                latest = flight
        return latest
    if not flight_id:
        raise ValueError("provide a flight id or pass --last")
    return store.get(flight_id)


def _positive_int(value: str) -> int:
    try:
        number = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be a whole number") from exc
    if number < 1:
        raise argparse.ArgumentTypeError("must be greater than zero")
    return number


def _print_table(headers: list[str], rows: list[list[str]]) -> None:
    widths = [len(header) for header in headers]
    for row in rows:
        for index, cell in enumerate(row):
            widths[index] = max(widths[index], len(cell))
    print("  ".join(header.ljust(widths[index]) for index, header in enumerate(headers)))
    print("  ".join("-" * width for width in widths))
    for row in rows:
        print("  ".join(cell.ljust(widths[index]) for index, cell in enumerate(row)))


def cmd_add(args: argparse.Namespace) -> int:
    flight = Flight.create(
        date=args.date,
        location=args.location,
        duration_min=args.duration,
        aircraft=args.aircraft,
        battery=args.battery,
        battery_cycles=args.cycles,
        conditions=args.conditions,
        incident=args.incident,
        notes=args.notes,
    )
    _store(args).add(flight)
    print(
        f"Logged flight {flight.id} on {flight.date}: "
        f"{flight.location}, {format_minutes(flight.duration_min)}, {flight.aircraft}"
    )
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    flights = _store(args).load()
    if not flights:
        print("No flights logged yet. Add one with: droneflight add --help")
        return 0
    flights.sort(key=lambda flight: (flight.date, flight.id), reverse=True)
    if args.limit is not None:
        flights = flights[: args.limit]
    rows = [
        [
            flight.id,
            flight.date,
            flight.location,
            str(flight.duration_min),
            flight.aircraft,
            flight.battery,
            str(flight.battery_cycles),
            "yes" if flight.incident else "",
        ]
        for flight in flights
    ]
    _print_table(
        ["ID", "DATE", "LOCATION", "MIN", "AIRCRAFT", "BATTERY", "CYCLES", "INCIDENT"],
        rows,
    )
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    flight = _resolve_flight(_store(args), args.flight_id, args.last)
    print(f"ID: {flight.id}")
    print(f"Date: {flight.date}")
    print(f"Location: {flight.location}")
    print(f"Duration: {flight.duration_min} min ({format_minutes(flight.duration_min)})")
    print(f"Aircraft: {flight.aircraft}")
    print(f"Battery: {flight.battery}")
    print(f"Battery cycles: {flight.battery_cycles}")
    print(f"Conditions: {flight.conditions}")
    print(f"Incident: {flight.incident or '(none)'}")
    print("Notes:")
    print(flight.notes or "(none)")
    return 0


def cmd_delete(args: argparse.Namespace) -> int:
    store = _store(args)
    flight = _resolve_flight(store, args.flight_id, args.last)
    if not args.yes:
        if not sys.stdin.isatty():
            print(
                "error: pass --yes to delete a flight in a non-interactive shell",
                file=sys.stderr,
            )
            return 1
        answer = input(
            f"Delete flight {flight.id} from {flight.date} at {flight.location}? [y/N] "
        ).strip().lower()
        if answer not in {"y", "yes"}:
            print("Cancelled.")
            return 0
    store.delete(flight.id)
    print(f"Deleted flight {flight.id} from {flight.date} at {flight.location}.")
    return 0


def cmd_summary(args: argparse.Namespace) -> int:
    summary = summarize(_store(args).load(), year=args.year)
    label = f" for {args.year}" if args.year else ""
    print(f"Flights{label}: {summary.total_flights}")
    print(f"Total time{label}: {summary.total_time} ({summary.total_hours} h)")
    if not summary.total_flights:
        return 0
    for title, groups in (
        ("By aircraft", summary.by_aircraft),
        ("By battery", summary.by_battery),
        ("By year", summary.by_year),
    ):
        print(f"\n{title}:")
        for group in groups:
            noun = "flight" if group.flights == 1 else "flights"
            print(
                f"  {group.name}: {group.flights} {noun}, "
                f"{format_minutes(group.minutes)}"
            )
    return 0


def cmd_batteries(args: argparse.Namespace) -> int:
    statuses = battery_statuses(_store(args).load(), threshold=args.threshold)
    if not statuses:
        print("No batteries logged yet. Add a flight with --battery and --cycles.")
        return 0
    rows = [
        [
            status.battery,
            str(status.flights),
            str(status.latest_cycles),
            format_minutes(status.total_minutes),
            status.status,
        ]
        for status in statuses
    ]
    _print_table(["BATTERY", "FLIGHTS", "CYCLES", "TIME", "STATUS"], rows)
    retiring = [status.battery for status in statuses if status.retire]
    if retiring:
        print(
            "\nRetirement due at "
            f"{args.threshold}+ cycles: {', '.join(retiring)}"
        )
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    flights = _store(args).load()
    flights.sort(key=lambda flight: (flight.date, flight.id))
    result = export(flights, args.format, args.output)
    if str(args.output) == "-":
        sys.stdout.write(result)
    else:
        print(f"Wrote {len(flights)} flights to {result}")
    return 0


def cmd_draft_notes(args: argparse.Namespace) -> int:
    store = _store(args)
    flight = _resolve_flight(store, args.flight_id, args.last)
    text = draft_flight_notes(
        flight,
        base_url=args.base_url,
        model=args.model,
        api_key=os.environ.get("OPENAI_API_KEY"),
        timeout=args.timeout,
    )
    print(text)
    if args.save:
        flight.notes = f"{flight.notes}\n\n{text}".strip() if flight.notes else text
        store.replace(flight)
        print(f"\nSaved notes to flight {flight.id}.")
    return 0


def _add_data_subcommand(sub) -> None:
    for parser in sub.choices.values():
        _add_data_option(parser, suppress=True)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="droneflight",
        description=(
            "Local-first flight log for recreational and Part 107 drone pilots. "
            "Educational tool, not legal or airworthiness advice."
        ),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    _add_data_option(parser)
    sub = parser.add_subparsers(dest="command", required=True)

    add = sub.add_parser("add", help="Log a flight")
    add.add_argument("--date", default=date_cls.today().isoformat(), help="YYYY-MM-DD")
    add.add_argument("--location", required=True, help="Where you flew")
    add.add_argument("--duration", required=True, type=int, help="Flight minutes")
    add.add_argument("--aircraft", required=True, help="Aircraft name or registration")
    add.add_argument("--battery", required=True, help="Battery pack id, e.g. M3P-2")
    add.add_argument("--cycles", required=True, type=int, help="Cumulative cycles on pack")
    add.add_argument("--conditions", required=True, help="Weather and site conditions")
    add.add_argument("--incident", default="", help="Incident or anomaly, if any")
    add.add_argument("--notes", default="", help="Freeform notes")
    add.set_defaults(func=cmd_add)

    list_cmd = sub.add_parser("list", help="List logged flights")
    list_cmd.add_argument(
        "--limit", type=_positive_int, default=None, help="Show only N newest"
    )
    list_cmd.set_defaults(func=cmd_list)

    show = sub.add_parser("show", help="Show every field for one flight")
    show.add_argument("flight_id", nargs="?", help="Flight id from the list command")
    show.add_argument("--last", action="store_true", help="Use the most recent flight")
    show.set_defaults(func=cmd_show)

    delete = sub.add_parser("delete", help="Delete a flight record")
    delete.add_argument("flight_id", nargs="?", help="Flight id from the list command")
    delete.add_argument("--last", action="store_true", help="Use the most recent flight")
    delete.add_argument("--yes", action="store_true", help="Skip the confirmation prompt")
    delete.set_defaults(func=cmd_delete)

    summary = sub.add_parser("summary", help="Show flight hours")
    summary.add_argument("--year", type=int, default=None, help="Filter to one year")
    summary.set_defaults(func=cmd_summary)

    batteries = sub.add_parser("batteries", help="Show battery cycles and retirement flags")
    batteries.add_argument(
        "--threshold",
        type=_positive_int,
        default=DEFAULT_RETIREMENT_CYCLES,
        help=f"Retirement cycle threshold (default {DEFAULT_RETIREMENT_CYCLES})",
    )
    batteries.set_defaults(func=cmd_batteries)

    export_cmd = sub.add_parser("export", help="Export flights as CSV or Markdown")
    export_cmd.add_argument("--format", choices=["csv", "md"], default="csv")
    export_cmd.add_argument("--output", required=True, help="File path, or - for stdout")
    export_cmd.set_defaults(func=cmd_export)

    draft = sub.add_parser("draft-notes", help="Draft notes with a local LLM endpoint")
    draft.add_argument("flight_id", nargs="?", help="Flight id from the list command")
    draft.add_argument("--last", action="store_true", help="Use the most recent flight")
    draft.add_argument(
        "--base-url",
        default=os.environ.get("DRONEFLIGHT_LLM_BASE", DEFAULT_BASE_URL),
        help=f"OpenAI-compatible base URL (default {DEFAULT_BASE_URL})",
    )
    draft.add_argument(
        "--model",
        default=os.environ.get("DRONEFLIGHT_LLM_MODEL", DEFAULT_MODEL),
        help=f"Model name (default {DEFAULT_MODEL})",
    )
    draft.add_argument("--timeout", type=float, default=60.0, help="Seconds")
    draft.add_argument("--save", action="store_true", help="Append notes to the flight")
    draft.set_defaults(func=cmd_draft_notes)

    _add_data_subcommand(sub)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except KeyError as exc:
        print(f"error: {exc.args[0] if exc.args else exc}", file=sys.stderr)
    except (ValueError, RuntimeError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
