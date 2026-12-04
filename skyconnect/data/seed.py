"""Deterministic fictional Miami operations fixture."""

from skyconnect.config import Settings
from skyconnect.data.database import connect, transaction


def seed(settings: Settings) -> None:
    with connect(settings.operational_db) as connection, transaction(connection):
        connection.executemany(
            "INSERT INTO airports VALUES (?, ?, ?) ON CONFLICT(code) DO NOTHING",
            [
                ("MIA", "Miami International", "America/New_York"),
                ("ATL", "Hartsfield-Jackson Atlanta", "America/New_York"),
                ("SJU", "Luis Munoz Marin International", "America/Puerto_Rico"),
            ],
        )
        connection.executemany(
            "INSERT INTO gates VALUES (?, ?, ?) ON CONFLICT(id) DO NOTHING",
            [("mia-d22", "MIA", "D22"), ("mia-d24", "MIA", "D24")],
        )
        connection.executemany(
            """INSERT INTO flights (
                id, flight_number, origin_code, destination_code,
                scheduled_departure_utc, scheduled_arrival_utc, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?) ON CONFLICT(id) DO NOTHING""",
            [
                ("demo-245", "SC245", "MIA", "ATL",
                 "2026-12-10T14:30:00Z", "2026-12-10T16:25:00Z", "scheduled"),
                ("demo-371", "SC371", "MIA", "SJU",
                 "2026-12-10T15:10:00Z", "2026-12-10T17:45:00Z", "scheduled"),
            ],
        )
        connection.executemany(
            """INSERT INTO gate_assignments (
                id, flight_id, gate_id, starts_at_utc, ends_at_utc
            ) VALUES (?, ?, ?, ?, ?) ON CONFLICT(id) DO NOTHING""",
            [
                ("gate-demo-245", "demo-245", "mia-d22",
                 "2026-12-10T13:30:00Z", "2026-12-10T14:45:00Z"),
                ("gate-demo-371", "demo-371", "mia-d24",
                 "2026-12-10T14:10:00Z", "2026-12-10T15:25:00Z"),
            ],
        )
        crew = [
            ("demo-c01", "Demo Captain Rowan", "MIA", "captain"),
            ("demo-c02", "Demo First Officer Linden", "MIA", "first_officer"),
            ("demo-c03", "Demo Cabin Crew Aspen", "MIA", "cabin_crew"),
        ]
        connection.executemany(
            """INSERT INTO crew_members (id, display_name, home_airport_code, crew_role)
            VALUES (?, ?, ?, ?) ON CONFLICT(id) DO NOTHING""", crew
        )
        connection.executemany(
            """INSERT INTO crew_qualifications VALUES (?, ?)
            ON CONFLICT(crew_id, qualification_code) DO NOTHING""",
            [(item[0], "DEMO-JET") for item in crew],
        )
        connection.executemany(
            """INSERT INTO crew_availability VALUES (?, ?, ?)
            ON CONFLICT(crew_id, starts_at_utc) DO NOTHING""",
            [(item[0], "2026-12-10T12:00:00Z", "2026-12-10T21:00:00Z") for item in crew],
        )
        connection.executemany(
            """INSERT INTO crew_slots (id, flight_id, crew_role, slot_number)
            VALUES (?, ?, ?, ?) ON CONFLICT(id) DO NOTHING""",
            [(f"{flight}-{item[3]}", flight, item[3], 1)
             for flight in ("demo-245", "demo-371") for item in crew],
        )
        connection.execute(
            """INSERT INTO crew_duty_blocks VALUES (?, ?, ?, ?)
            ON CONFLICT(id) DO NOTHING""",
            ("demo-duty-c01", "demo-c01", "2026-12-09T14:00:00Z", "2026-12-09T20:00:00Z"),
        )
        connection.execute(
            """INSERT INTO crew_assignments (id, slot_id, crew_id, starts_at_utc, ends_at_utc)
            VALUES (?, ?, ?, ?, ?) ON CONFLICT(id) DO NOTHING""",
            ("demo-assignment-c01", "demo-245-captain", "demo-c01",
             "2026-12-10T13:30:00Z", "2026-12-10T16:45:00Z"),
        )
