"""Initialize the reservation database, seed fiction, or provision a local key."""

import argparse
import secrets
from pathlib import Path

from skyconnect.config import Settings
from skyconnect.data.database import connect, transaction
from skyconnect.legacy.store import database_path, initialize

EAST = "America/New_York"


def seed(path: Path) -> None:
    with connect(path) as db, transaction(db):
        db.execute("INSERT INTO passengers VALUES ('demo-traveler', 'Demo Traveler') ON CONFLICT DO NOTHING")
        flights = [
            ("l245", "demo-245", "SC245", "MIA", "ATL", EAST, EAST, "14:30", "16:25"),
            ("l371", "demo-371", "SC371", "MIA", "SJU", EAST, "America/Puerto_Rico", "15:10", "17:45"),
            ("l501", None, "SC501", "ATL", "JFK", EAST, EAST, "17:10", "19:15"),
            ("l502", None, "SC502", "ATL", "JFK", EAST, EAST, "16:50", "18:55"),
            ("l503", None, "SC503", "ATL", "JFK", EAST, EAST, "16:00", "18:05"),
            ("l504", None, "SC504", "ATL", "JFK", EAST, EAST, None, "19:10"),
            ("l604", None, "SC604", "PHL", "MIA", EAST, EAST, "10:20", "13:20"),
        ]
        db.executemany(
            "INSERT INTO flight_inventory VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT DO NOTHING",
            [(*row[:-2], *(f"2026-12-10T{clock}:00Z" if clock else None for clock in row[-2:]))
             for row in flights],
        )
        db.executemany(
            "INSERT INTO cabin_inventory VALUES (?, ?, ?, ?) ON CONFLICT DO NOTHING",
            [("l245", "Business", 20, 14), ("l245", "Economy", 160, 130),
             ("l371", "Business", 16, 16), ("l371", "Economy", 144, 144)],
        )
        bookings = {
            "MIA001": ("l245", "l501"), "MIA002": ("l371",), "TIGHT1": ("l245", "l502"),
            "MISSED": ("l245", "l503"), "NODATA": ("l245", "l504"),
            "MIAGT1": ("l604", "l371"), "AWAY01": ("l501",),
        }
        db.executemany(
            "INSERT INTO bookings VALUES (?, 'demo-traveler') ON CONFLICT DO NOTHING",
            [(reference,) for reference in bookings],
        )
        db.executemany(
            "INSERT INTO itinerary_segments VALUES (?, ?, ?) ON CONFLICT DO NOTHING",
            [(reference, sequence, flight) for reference, legs in bookings.items()
             for sequence, flight in enumerate(legs, 1)],
        )


def create_key(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("x", encoding="ascii") as output:
            output.write(secrets.token_urlsafe(32))
    except FileExistsError:
        print("Existing legacy service key retained.")
    else:
        print("Created local legacy service key.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("init", "seed", "key"))
    args = parser.parse_args()
    if args.action == "key":
        create_key(Settings.from_environment().legacy_key_file)
        return
    path = database_path()
    initialize(path)
    if args.action == "seed":
        seed(path)
    print(f"Legacy reservation database ready: {path}")


if __name__ == "__main__":
    main()
