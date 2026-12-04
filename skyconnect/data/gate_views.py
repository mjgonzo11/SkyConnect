"""Gate-specific projection of Miami operational data."""

from pathlib import Path

from skyconnect.data.database import connect


def gate_operations(path: Path, flight_id: str | None = None) -> list[dict]:
    with connect(path, read_only=True) as db:
        return [dict(row) for row in db.execute(
            """SELECT f.id, f.flight_number, f.origin_code, f.destination_code,
                      f.scheduled_departure_utc, f.scheduled_arrival_utc,
                      f.estimated_departure_utc, f.estimated_arrival_utc,
                      f.status, f.confirmed_at_utc, g.code AS gate, g.airport_code AS gate_airport,
                      CASE WHEN f.status='delayed' THEN COALESCE(f.published_reason, (
                          SELECT a.reason FROM flight_status_audit a WHERE a.flight_id=f.id
                          AND a.confirmed_at_utc=f.confirmed_at_utc ORDER BY a.id DESC LIMIT 1
                      )) END AS delay_reason,
                      (SELECT count(*) FROM crew_slots s WHERE s.flight_id=f.id) AS required_slots,
                      (SELECT count(*) FROM crew_slots s JOIN crew_assignments ca ON ca.slot_id=s.id
                       WHERE s.flight_id=f.id AND ca.active=1) AS staffed_slots
               FROM flights f
               LEFT JOIN gate_assignments ga ON ga.flight_id=f.id AND ga.active=1
               LEFT JOIN gates g ON g.id=ga.gate_id
               WHERE (f.origin_code='MIA' OR f.destination_code='MIA')
                 AND (? IS NULL OR f.id=?)
               ORDER BY f.scheduled_departure_utc, f.id""", (flight_id, flight_id),
        )]
