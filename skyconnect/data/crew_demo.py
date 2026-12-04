"""Optional fictional Phase 4 fixtures for an isolated Miami study."""

from skyconnect.config import Settings
from skyconnect.data.database import connect, initialize, transaction
from skyconnect.data.seed import seed


def seed_crew_demo(settings: Settings) -> None:
    with connect(settings.operational_db) as db, transaction(db):
        db.executemany(
            """INSERT INTO crew_members (id, display_name, home_airport_code, crew_role)
               VALUES (?, ?, 'MIA', ?) ON CONFLICT(id) DO NOTHING""",
            [
                ("demo-c11", "Demo Captain Cedar", "captain"),
                ("demo-c12", "Demo Captain Vale", "captain"),
                ("demo-c21", "Demo First Officer Ash", "first_officer"),
                ("demo-c22", "Demo First Officer Birch", "first_officer"),
                ("demo-c23", "Demo First Officer Oak", "first_officer"),
            ],
        )
        db.executemany(
            "INSERT INTO crew_qualifications VALUES (?, 'DEMO-JET') ON CONFLICT DO NOTHING",
            [(crew_id,) for crew_id in ("demo-c11", "demo-c12", "demo-c22", "demo-c23")],
        )
        db.executemany(
            "INSERT INTO crew_availability VALUES (?, ?, ?) ON CONFLICT DO NOTHING",
            [(crew_id, "2026-12-10T12:00:00Z", end) for crew_id, end in (
                ("demo-c11", "2026-12-10T21:00:00Z"), ("demo-c12", "2026-12-10T21:00:00Z"),
                ("demo-c21", "2026-12-10T21:00:00Z"), ("demo-c22", "2026-12-10T14:30:00Z"),
                ("demo-c23", "2026-12-10T21:00:00Z"),
            )],
        )
        db.executemany(
            "INSERT INTO crew_duty_blocks VALUES (?, ?, ?, ?) ON CONFLICT(id) DO NOTHING",
            [
                ("phase4-rest", "demo-c01", "2026-12-10T06:00:00Z", "2026-12-10T08:00:00Z"),
                ("phase4-long", "demo-c23", "2026-12-10T04:00:00Z", "2026-12-10T14:10:00Z"),
            ],
        )
        db.execute(
            """INSERT INTO crew_slots (id, flight_id, crew_role, slot_number, qualification_code)
               VALUES ('demo-371-special', 'demo-371', 'cabin_crew', 2, 'DEMO-SPECIAL')
               ON CONFLICT(id) DO NOTHING""",
        )


def main() -> None:
    settings = Settings.from_environment()
    initialize(settings)
    seed(settings)
    seed_crew_demo(settings)
    print("Phase 4 fictional Miami fixtures are ready.")


if __name__ == "__main__":
    main()
