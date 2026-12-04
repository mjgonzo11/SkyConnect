"""Reservation-owned SQLite initialization and read projections."""

import os
from importlib.resources import files
from pathlib import Path

from skyconnect.data.database import connect


def database_path() -> Path:
    return Path(os.environ.get("SKYCONNECT_LEGACY_DB", "var/legacy/reservations.sqlite3")).resolve()


def initialize(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with connect(path) as db:
        db.execute("BEGIN IMMEDIATE")
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version == 0:
            ddl = files("skyconnect.legacy").joinpath("schema.sql").read_text(encoding="utf-8")
            for statement in ddl.split(";"):
                if statement.strip():
                    db.execute(statement)
            db.execute("PRAGMA user_version=1")
        elif version != 1:
            raise RuntimeError(f"Unsupported legacy schema version: {version}")
        db.commit()


def inventory(path: Path, flight_id: str) -> list[dict]:
    with connect(path, read_only=True) as db:
        return [dict(row) for row in db.execute(
            """SELECT c.cabin, c.capacity, c.reserved FROM cabin_inventory c
               JOIN flight_inventory f ON f.id=c.flight_id
               WHERE f.operational_id=? ORDER BY c.cabin""", (flight_id,),
        )]


def itinerary(path: Path, reference: str) -> list[dict]:
    with connect(path, read_only=True) as db:
        return [dict(row) for row in db.execute(
            """SELECT s.sequence, f.operational_id, f.flight_number, f.origin, f.destination,
                      f.departure_zone, f.arrival_zone, f.scheduled_departure, f.scheduled_arrival
               FROM itinerary_segments s JOIN flight_inventory f ON f.id=s.flight_id
               WHERE s.reference=? AND EXISTS (
                   SELECT 1 FROM itinerary_segments ms JOIN flight_inventory mf ON mf.id=ms.flight_id
                   WHERE ms.reference=s.reference AND (mf.origin='MIA' OR mf.destination='MIA')
               )
               ORDER BY s.sequence""", (reference,),
        )]
