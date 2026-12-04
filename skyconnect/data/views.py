"""Read-only projections for the Miami client workspaces."""

from pathlib import Path

from skyconnect.data.database import connect


def miami_flights(path: Path, *, operations: bool = False) -> list[dict]:
    private_columns = "f.id, f.version," if operations else ""
    with connect(path, read_only=True) as connection:
        rows = connection.execute(
            f"""SELECT {private_columns} f.flight_number, f.origin_code, f.destination_code,
                      f.scheduled_departure_utc, f.estimated_departure_utc,
                      f.status, f.confirmed_at_utc, g.code AS gate
               FROM flights f
               LEFT JOIN gate_assignments a ON a.flight_id = f.id AND a.active = 1
               LEFT JOIN gates g ON g.id = a.gate_id AND g.airport_code = 'MIA'
               WHERE f.origin_code = 'MIA' OR f.destination_code = 'MIA'
               ORDER BY f.scheduled_departure_utc, f.id"""
        ).fetchall()
    return [dict(row) for row in rows]


def crew_schedule(path: Path, crew_id: str | None) -> list[dict]:
    with connect(path, read_only=True) as connection:
        rows = connection.execute(
            """SELECT f.flight_number, f.origin_code, f.destination_code,
                      a.starts_at_utc, a.ends_at_utc, s.crew_role, f.status,
                      f.estimated_departure_utc, f.confirmed_at_utc
               FROM crew_assignments a
               JOIN crew_slots s ON s.id = a.slot_id
               JOIN flights f ON f.id = s.flight_id
               WHERE a.crew_id = ? AND a.active = 1
                 AND (f.origin_code = 'MIA' OR f.destination_code = 'MIA')
               ORDER BY a.starts_at_utc, a.id""",
            (crew_id,),
        ).fetchall()
    return [dict(row) for row in rows]
