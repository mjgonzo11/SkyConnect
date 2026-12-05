"""Run a bounded export or the independent Miami nightly worker."""

import argparse
import json
import os
import re
import signal
from datetime import UTC, datetime, time, timedelta
from threading import Event

from skyconnect.config import Settings
from skyconnect.reporting.export import MIAMI, ExportError, export, utc_now
from skyconnect.reporting.reports import report


def scheduled_period(now, at: time) -> str:
    local = now.astimezone(MIAMI)
    day = local.date()
    first_occurrence = datetime.combine(day, at, MIAMI).astimezone(UTC)
    already_due = local.time() >= at or (local.fold and now.astimezone(UTC) >= first_occurrence)
    if not already_due:
        day -= timedelta(days=1)
    return day.isoformat()


def clock_time(value: str) -> time:
    if not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", value):
        raise argparse.ArgumentTypeError("Use HH:MM in Miami local time.")
    return time.fromisoformat(value)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("export", "status", "run"))
    parser.add_argument("--limit", type=int, default=os.getenv("SKYCONNECT_REPORTING_BATCH", "1000"))
    parser.add_argument("--at", type=clock_time, default=os.getenv("SKYCONNECT_REPORTING_AT", "00:00"))
    parser.add_argument("--poll", type=int, default=os.getenv("SKYCONNECT_REPORTING_POLL", "60"))
    parser.add_argument("--once", action="store_true", help="Check the latest due nightly period once and exit.")
    args = parser.parse_args()
    if not 1 <= args.limit <= 5000 or not 1 <= args.poll <= 3600 or (args.once and args.command != "run"):
        parser.error("Use limit 1–5000, poll 1–3600 seconds, and --once only with run.")
    settings = Settings.from_environment()
    try:
        if args.command == "status":
            print(json.dumps(report(settings)["status"], indent=2))
        elif args.command == "export":
            print(json.dumps(export(settings, limit=args.limit)))
        elif args.once:
            print(json.dumps(export(settings, limit=args.limit, period=scheduled_period(utc_now(), args.at))))
        else:
            stopped = Event()
            signal.signal(signal.SIGTERM, lambda *_: stopped.set())
            print(f"Miami reporting worker ready, configured time {args.at:%H:%M}.", flush=True)
            completed = None
            while not stopped.is_set():
                period = scheduled_period(utc_now(), args.at)
                if period != completed:
                    try:
                        result = export(settings, limit=args.limit, period=period)
                        print(json.dumps(result), flush=True)
                        completed = period
                    except ExportError as error:
                        if error.code == "interrupted":
                            break
                        print(str(error), flush=True)
                stopped.wait(args.poll)
    except ExportError as error:
        raise SystemExit(str(error)) from None
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
