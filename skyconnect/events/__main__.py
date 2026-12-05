"""Independent dispatcher and local delivery administration."""

import argparse
import json
import math
import os
import signal
import sqlite3
import threading

from skyconnect.config import Settings
from skyconnect.data.database import OPERATIONAL_SCHEMA_VERSION, connect
from skyconnect.events.bus import EventBus, Policy


def positive(value: str) -> float:
    result = float(value)
    if not math.isfinite(result) or result <= 0:
        raise argparse.ArgumentTypeError("Expected a positive finite value")
    return result


def bounded_integer(value: str) -> int:
    result = int(value)
    if not 1 <= result <= 500:
        raise argparse.ArgumentTypeError("Expected an integer from 1 through 500")
    return result


def polling_interval(value: str) -> float:
    result = positive(value)
    if result < .05:
        raise argparse.ArgumentTypeError("The minimum poll interval is 0.05 seconds")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", nargs="?", choices=("run", "once", "status", "failed", "replay"), default="run")
    parser.add_argument("event_id", nargs="?")
    parser.add_argument("--poll", type=polling_interval, default=os.getenv("SKYCONNECT_EVENTS_POLL", "1"))
    parser.add_argument("--batch", type=bounded_integer, default=os.getenv("SKYCONNECT_EVENTS_BATCH", "25"))
    parser.add_argument("--attempts", type=bounded_integer, default=os.getenv("SKYCONNECT_EVENTS_ATTEMPTS", "5"))
    parser.add_argument("--initial-delay", type=positive, default=os.getenv("SKYCONNECT_EVENTS_INITIAL_DELAY", "1"))
    parser.add_argument("--max-delay", type=positive, default=os.getenv("SKYCONNECT_EVENTS_MAX_DELAY", "30"))
    args = parser.parse_args()
    if (args.action == "replay") != bool(args.event_id):
        parser.error("Supply an event ID only for replay.")
    path = Settings.from_environment().operational_db
    try:
        with connect(path, read_only=True) as db:
            if db.execute("PRAGMA user_version").fetchone()[0] != OPERATIONAL_SCHEMA_VERSION:
                raise sqlite3.Error
    except sqlite3.Error:
        raise SystemExit("Initialize the operational study database before starting the dispatcher.") from None
    bus = EventBus(path, Policy(args.batch, args.attempts, args.initial_delay, args.max_delay))
    if args.action == "status":
        print(json.dumps(bus.status()))
    elif args.action == "failed":
        print(json.dumps(bus.failed(), indent=2))
    elif args.action == "replay":
        if not bus.replay(args.event_id):
            raise SystemExit("Event is not an eligible transient dead letter.")
        print(f"Queued {args.event_id} for replay.")
    elif args.action == "once":
        published, attempts = bus.step()
        print(f"Published {published}; delivery attempts {attempts}.")
    else:
        print("SkyConnect event dispatcher ready.", flush=True)
        stopped = threading.Event()
        signal.signal(signal.SIGTERM, lambda *_: stopped.set())
        try:
            while not stopped.is_set():
                try:
                    bus.step()
                except sqlite3.Error:
                    print("Operational database unavailable; dispatcher will retry.", flush=True)
                stopped.wait(args.poll)
        except KeyboardInterrupt:
            pass
        print("SkyConnect event dispatcher stopped.")


if __name__ == "__main__":
    main()
