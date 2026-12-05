"""Incremental export of immutable, allowlisted Miami facts."""

import json
import re
import sqlite3
from datetime import UTC, datetime
from uuid import uuid4
from zoneinfo import ZoneInfo

from skyconnect.data.database import HISTORICAL_SCHEMA_VERSION, OPERATIONAL_SCHEMA_VERSION, connect, transaction
from skyconnect.data.flight_status import utc_text
from skyconnect.events.projections import CREW_TITLES, FLIGHT_STATUS, ISSUE_KINDS, InvalidEvent, parse_time
from skyconnect.reporting.metrics import totals

MIAMI = ZoneInfo("America/New_York")
MESSAGES = {
    "historical_unavailable": "Historical store is unavailable or requires migration.",
    "operational_unavailable": "Operational export source is unavailable or requires migration.",
    "history_busy": "Another local export or historical writer is active. Retry later.",
    "legacy_watermark": "Legacy successful watermark is incompatible with the bus sequence. Use a reconciled copy.",
    "sequence_conflict": "Export sequence or event identity conflicts with existing data.",
    "interrupted": "Export was interrupted before commit.",
    "historical_write_failed": "Historical export could not be committed.",
}


class ExportError(Exception):
    def __init__(self, code: str):
        self.code = code
        super().__init__(MESSAGES[code])


def utc_now():
    return datetime.now(UTC)


def require_schema(db, version: int, code: str) -> None:
    if db.execute("PRAGMA user_version").fetchone()[0] != version:
        raise ExportError(code)


def watermark(db) -> int:
    return db.execute(
        "SELECT COALESCE(MAX(high_watermark),0) FROM export_runs WHERE status='succeeded' AND mode IS NOT NULL"
    ).fetchone()[0]


def extract(path, lower: int, limit: int) -> list:
    try:
        with connect(path, read_only=True) as source:
            source.execute("BEGIN")
            require_schema(source, OPERATIONAL_SCHEMA_VERSION, "operational_unavailable")
            upper = source.execute("SELECT COALESCE(MAX(sequence),0) FROM event_export_sequence").fetchone()[0]
            if upper < lower:
                raise ExportError("sequence_conflict")
            bound = min(upper, lower + limit)
            rows = source.execute(
                """SELECT s.sequence, b.id, b.producer, b.producer_id, b.event_type, b.flight_id,
                          b.occurred_at_utc, b.payload_json, b.validation_error,
                          (f.origin_code='MIA' OR f.destination_code='MIA') AS miami_scope
                   FROM event_export_sequence s JOIN bus_events b ON b.id=s.event_id
                   JOIN flights f ON f.id=b.flight_id
                   WHERE s.sequence > ? AND s.sequence <= ? ORDER BY s.sequence LIMIT ?""",
                (lower, bound, limit),
            ).fetchall()
            if len(rows) != bound - lower:
                raise ExportError("sequence_conflict")
            return rows
    except sqlite3.Error:
        raise ExportError("operational_unavailable") from None


def project(event) -> tuple[tuple | None, str | None]:
    if event["validation_error"] is not None:
        return None, "bus_validation_failed"
    if not event["miami_scope"]:
        return None, "outside_hub"
    producer, event_type = event["producer"], event["event_type"]
    is_flight = producer == "flight" and event_type == "flight.status_changed"
    if not is_flight and not (producer == "crew" and event_type in CREW_TITLES):
        return None, "unsupported_type"
    try:
        occurred = parse_time(event["occurred_at_utc"])
        local_date = occurred.astimezone(MIAMI).date().isoformat()
    except (InvalidEvent, OverflowError):
        return None, "invalid_timestamp"
    try:
        payload = json.loads(event["payload_json"])
    except (ValueError, TypeError, RecursionError):
        return None, "invalid_payload"
    if (not isinstance(payload, dict)
            or event["id"] != f"{producer}:{event['producer_id']}"
            or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", event["flight_id"])):
        return None, "invalid_payload"
    status = payload.get("status") if is_flight else None
    kind = payload.get("kind") if not is_flight and not event_type.startswith("crew.assignment_") else None
    if is_flight and (not isinstance(status, str) or status not in FLIGHT_STATUS):
        return None, "invalid_payload"
    if not is_flight and not event_type.startswith("crew.assignment_") and (
        not isinstance(kind, str) or kind not in ISSUE_KINDS
    ):
        return None, "invalid_payload"
    if event_type == "crew.rest_violation_detected" and kind != "insufficient_rest":
        return None, "invalid_payload"
    return (event["id"], event["sequence"], event_type, utc_text(occurred),
            producer, event["flight_id"], local_date, status, kind), None


def store_batch(db, rows, recorded: str) -> tuple[int, int]:
    affected = set()
    rejected = 0
    for row in rows:
        pair = (row["id"], row["sequence"])
        if db.execute(
            """SELECT 1 FROM historical_events WHERE event_id=? OR source_sequence=?
               UNION ALL SELECT 1 FROM historical_rejections WHERE event_id=? OR source_sequence=?""",
            (*pair, *pair),
        ).fetchone():
            raise ExportError("sequence_conflict")
        fact, reason = project(row)
        if fact is None:
            db.execute(
                "INSERT INTO historical_rejections VALUES (?,?,?,?)", (*pair, reason, recorded),
            )
            rejected += 1
        else:
            db.execute(
                """INSERT INTO historical_events
                   (event_id,source_sequence,event_type,occurred_at_utc,producer,flight_id,
                    event_local_date,flight_status,issue_kind,hub_code,recorded_at_utc)
                   VALUES (?,?,?,?,?,?,?,?,?,'MIA',?)""", (*fact, recorded),
            )
            affected.add(fact[6])
    for day in sorted(affected):
        db.executemany(
            """INSERT INTO daily_metrics
               (hub_code,service_date,metric_name,metric_value,sequenced_value,legacy_value_frozen)
               VALUES ('MIA',?,?,?,?,0)
               ON CONFLICT(hub_code,service_date,metric_name) DO UPDATE SET
                 sequenced_value=excluded.sequenced_value,
                 metric_value=CASE WHEN daily_metrics.legacy_value_frozen=1
                                   THEN daily_metrics.metric_value ELSE excluded.metric_value END""",
            [(day, name, value, value) for name, value in totals(db, day, day).items()],
        )
    return len(rows) - rejected, rejected


def record_run(db, run_id, started, completed, lower, upper, mode, period, *, counts=(0, 0), failure=None):
    db.execute(
        """INSERT INTO export_runs
           (id,started_at_utc,completed_at_utc,high_watermark,status,mode,scheduled_period,
            starting_watermark,accepted_count,rejected_count,failure_code)
           VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
        (run_id, started, completed, upper, "failed" if failure else "succeeded",
         mode, period, lower, *counts, failure),
    )


def export(settings, *, limit: int = 1000, period: str | None = None, clock=utc_now) -> dict:
    if not 1 <= limit <= 5000:
        raise ValueError("Export limit must be between 1 and 5000.")
    started, run_id = utc_text(clock()), str(uuid4())
    mode = "nightly" if period is not None else "manual"
    lower = 0
    writable = False
    try:
        with connect(settings.historical_db, must_exist=True) as history, transaction(history):
            require_schema(history, HISTORICAL_SCHEMA_VERSION, "historical_unavailable")
            writable = True
            lower = watermark(history)
            if period is not None and history.execute(
                "SELECT 1 FROM export_runs WHERE scheduled_period=? AND mode='nightly' AND status='succeeded'",
                (period,),
            ).fetchone():
                return {"status": "already_exported", "period": period, "watermark": lower}
            if history.execute(
                "SELECT 1 FROM export_runs WHERE status='succeeded' AND mode IS NULL AND high_watermark>0"
            ).fetchone():
                raise ExportError("legacy_watermark")
            # Read and close the operational snapshot before writing any historical facts.
            rows = extract(settings.operational_db, lower, limit)
            completed = utc_text(clock())
            close_abandoned(history, completed)
            accepted, rejected = store_batch(history, rows, completed)
            upper = rows[-1]["sequence"] if rows else lower
            record_run(history, run_id, started, utc_text(clock()), lower, upper, mode, period,
                       counts=(accepted, rejected))
        return {"status": "succeeded", "accepted": accepted, "rejected": rejected, "watermark": upper}
    except (ExportError, sqlite3.Error, KeyboardInterrupt) as error:
        if isinstance(error, ExportError):
            code = error.code
        elif isinstance(error, KeyboardInterrupt):
            code = "interrupted"
        elif (getattr(error, "sqlite_errorcode", 0) & 255) in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
            code = "history_busy"
        else:
            code = "historical_write_failed" if writable else "historical_unavailable"
        if writable:
            try:
                with connect(settings.historical_db, must_exist=True) as history, transaction(history):
                    completed = utc_text(clock())
                    close_abandoned(history, completed)
                    record_run(history, run_id, started, completed, lower, lower, mode, period, failure=code)
            except sqlite3.Error:
                pass
        raise ExportError(code) from None


def close_abandoned(db, completed):
    db.execute(
        """UPDATE export_runs SET status='failed', completed_at_utc=?, failure_code='interrupted'
           WHERE status='running'""", (completed,),
    )
