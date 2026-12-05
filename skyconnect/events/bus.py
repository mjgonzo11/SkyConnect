"""Durable publication and transactional delivery for the local event bus."""

import json
import logging
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from skyconnect.data.database import connect, transaction
from skyconnect.data.flight_status import utc_text
from skyconnect.events.projections import InvalidEvent, normalize, notifications, parse_time

CONSUMER = "in_app_notifications"

FLIGHT_DISCOVERY = """
SELECT o.*, o.aggregate_version AS position, f.flight_number FROM outbox_events o
JOIN flights f ON f.id = o.flight_id
WHERE NOT EXISTS (SELECT 1 FROM bus_events b WHERE b.producer='flight' AND b.producer_id=o.id)
ORDER BY o.id LIMIT ?
"""
CREW_DISCOVERY = """
SELECT o.*, o.id AS position, f.flight_number, a.before_json FROM crew_outbox_events o
JOIN crew_scheduling_audit a ON a.id = o.audit_id
JOIN flights f ON f.id = o.flight_id
WHERE NOT EXISTS (SELECT 1 FROM bus_events b WHERE b.producer='crew' AND b.producer_id=o.id)
ORDER BY o.id LIMIT ?
"""


@dataclass(frozen=True)
class Policy:
    batch: int = 25
    max_attempts: int = 5
    initial_delay: float = 1.0
    max_delay: float = 30.0


def now_utc() -> datetime:
    return datetime.now(UTC)


class EventBus:
    def __init__(self, path: Path, policy: Policy = Policy(), clock=now_utc):
        self.path = path
        self.policy = policy
        self.clock = clock

    def publish(self) -> int:
        now = self.clock()
        count = 0
        with connect(self.path) as db, transaction(db):
            for producer, query in (("flight", FLIGHT_DISCOVERY), ("crew", CREW_DISCOVERY)):
                for row in db.execute(query, (self.policy.batch,)).fetchall():
                    crew_ids = []
                    if producer == "flight":
                        crew_ids = [item["crew_id"] for item in db.execute(
                            "SELECT crew_id FROM flight_event_crew WHERE outbox_id=? ORDER BY crew_id", (row["id"],),
                        )]
                    validation_error = None
                    try:
                        payload = normalize(row, producer, crew_ids)
                        occurred = utc_text(parse_time(row["occurred_at_utc"]))
                    except InvalidEvent as error:
                        validation_error = str(error)
                        payload = {}
                        occurred = row["occurred_at_utc"]
                    event_id = f"{producer}:{row['id']}"
                    db.execute(
                        """INSERT INTO bus_events
                           (id,producer,producer_id,event_type,flight_id,stream_position,occurred_at_utc,
                            published_at_utc,payload_json,validation_error) VALUES (?,?,?,?,?,?,?,?,?,?)""",
                        (event_id, producer, row["id"], row["event_type"], row["flight_id"], row["position"],
                         occurred, utc_text(now), json.dumps(payload), validation_error),
                    )
                    db.execute(
                        "INSERT INTO event_deliveries (event_id,consumer,eligible_at) VALUES (?,?,?)",
                        (event_id, CONSUMER, now.timestamp()),
                    )
                    count += 1
        return count

    def deliver_one(self) -> bool:
        now = self.clock()
        with connect(self.path) as db, transaction(db):
            row = db.execute(
                """SELECT e.*, d.attempts, d.cycle_attempts FROM event_deliveries d
                   JOIN bus_events e ON e.id=d.event_id
                   WHERE d.consumer=? AND d.state IN ('pending','retry') AND d.eligible_at<=?
                   AND NOT EXISTS (
                       SELECT 1 FROM bus_events previous
                       JOIN event_deliveries waiting ON waiting.event_id=previous.id
                       WHERE previous.producer=e.producer AND previous.flight_id=e.flight_id
                         AND previous.stream_position<e.stream_position AND waiting.consumer=d.consumer
                         AND waiting.state IN ('pending','retry')
                   )
                   ORDER BY d.eligible_at, e.producer, e.producer_id LIMIT 1""",
                (CONSUMER, now.timestamp()),
            ).fetchone()
            if row is None:
                return False
            db.execute("SAVEPOINT notification_effects")
            try:
                self._create_notifications(db, row, now)
            except (InvalidEvent, sqlite3.Error) as error:
                db.execute("ROLLBACK TO notification_effects")
                db.execute("RELEASE notification_effects")
                self._fail(db, row, now, error)
            else:
                db.execute("RELEASE notification_effects")
                db.execute(
                    """UPDATE event_deliveries SET state='completed', attempts=attempts+1,
                       cycle_attempts=cycle_attempts+1, completed_at_utc=?
                       WHERE event_id=? AND consumer=?""", (utc_text(now), row["id"], CONSUMER),
                )
        return True

    @staticmethod
    def _create_notifications(db, row, now):
        if row["validation_error"]:
            raise InvalidEvent(row["validation_error"])
        payload = json.loads(row["payload_json"])
        for audience, recipient, category, title, message in notifications(row["event_type"], payload):
            db.execute(
                """INSERT INTO notifications
                   (event_id,audience,recipient,category,flight_number,title,message,occurred_at_utc,created_at_utc)
                   VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT(event_id,audience,recipient) DO NOTHING""",
                (row["id"], audience, recipient, category, payload["flight_number"], title, message,
                 row["occurred_at_utc"], utc_text(now)),
            )

    def _fail(self, db, row, now, error):
        permanent = isinstance(error, InvalidEvent)
        attempts = row["cycle_attempts"] + 1
        exhausted = attempts >= self.policy.max_attempts
        logging.getLogger("skyconnect.events").warning(
            "Event delivery failed (%s)", "terminal" if permanent or exhausted else "retry scheduled",
        )
        delay = min(self.policy.max_delay, self.policy.initial_delay * 2 ** min(30, attempts - 1))
        db.execute(
            """UPDATE event_deliveries SET state=?, attempts=attempts+1, cycle_attempts=?,
               eligible_at=?, failure_kind=?, failure_detail=?, failed_at_utc=?
               WHERE event_id=? AND consumer=?""",
            ("dead" if permanent or exhausted else "retry", attempts, now.timestamp() + delay,
             "permanent" if permanent else "transient",
             str(error) if permanent else "Notification database write failed",
             utc_text(now), row["id"], CONSUMER),
        )

    def step(self) -> tuple[int, int]:
        published = self.publish()
        attempts = 0
        while attempts < self.policy.batch and self.deliver_one():
            attempts += 1
        return published, attempts

    def status(self) -> dict[str, int]:
        counts = dict.fromkeys(("pending", "retry", "completed", "dead"), 0)
        with connect(self.path, read_only=True) as db:
            counts.update(dict(db.execute("SELECT state, COUNT(*) FROM event_deliveries GROUP BY state")))
        return counts

    def failed(self) -> list[dict]:
        with connect(self.path, read_only=True) as db:
            return [dict(row) for row in db.execute(
                """SELECT event_id, consumer, state, attempts, cycle_attempts, replay_count, eligible_at,
                          failure_kind, failure_detail, failed_at_utc
                   FROM event_deliveries WHERE state IN ('retry','dead')
                   ORDER BY failed_at_utc DESC, event_id LIMIT 100""",
            )]

    def replay(self, event_id: str) -> bool:
        with connect(self.path) as db, transaction(db):
            updated = db.execute(
                """UPDATE event_deliveries SET state='pending', cycle_attempts=0,
                   replay_count=replay_count+1, eligible_at=?
                   WHERE event_id=? AND consumer=? AND state='dead' AND failure_kind='transient'""",
                (self.clock().timestamp(), event_id, CONSUMER),
            )
            return updated.rowcount == 1
