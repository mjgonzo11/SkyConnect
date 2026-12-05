"""Read-only historical reporting with optional operational coverage."""

import sqlite3
from datetime import date, timedelta

from skyconnect.data.database import HISTORICAL_SCHEMA_VERSION, OPERATIONAL_SCHEMA_VERSION, connect
from skyconnect.reporting.export import ExportError, require_schema, watermark
from skyconnect.reporting.metrics import METRICS, totals

MAX_REPORT_DAYS = 90


def historical_status(db) -> dict:
    success = db.execute(
        """SELECT completed_at_utc FROM export_runs WHERE status='succeeded' AND mode IS NOT NULL
           ORDER BY completed_at_utc DESC,rowid DESC LIMIT 1""",
    ).fetchone()
    latest = db.execute(
        """SELECT status,mode,started_at_utc,completed_at_utc,accepted_count,rejected_count,failure_code
           FROM export_runs ORDER BY started_at_utc DESC,rowid DESC LIMIT 1""",
    ).fetchone()
    return {
        "ever_exported": success is not None,
        "last_success_at_utc": success[0] if success else None,
        "watermark": watermark(db),
        "latest_run": dict(latest) if latest else None,
        "historical_events": db.execute("SELECT count(*) FROM historical_events WHERE producer IS NOT NULL").fetchone()[0],
        "legacy_events_excluded": db.execute("SELECT count(*) FROM historical_events WHERE producer IS NULL").fetchone()[0],
        "rejected_events": db.execute("SELECT count(*) FROM historical_rejections").fetchone()[0],
    }


def coverage(path, after: int) -> dict:
    try:
        with connect(path, read_only=True) as db:
            db.execute("BEGIN")
            require_schema(db, OPERATIONAL_SCHEMA_VERSION, "operational_unavailable")
            row = db.execute(
                """SELECT (SELECT count(*) FROM event_export_sequence WHERE sequence>?) AS awaiting_export,
                   (SELECT count(*) FROM outbox_events o WHERE NOT EXISTS (
                     SELECT 1 FROM bus_events b WHERE b.producer='flight' AND b.producer_id=o.id))
                   + (SELECT count(*) FROM crew_outbox_events o WHERE NOT EXISTS (
                     SELECT 1 FROM bus_events b WHERE b.producer='crew' AND b.producer_id=o.id))
                   AS awaiting_publication""", (after,),
            ).fetchone()
            return dict(row)
    except (sqlite3.Error, ExportError):
        return {"awaiting_export": None, "awaiting_publication": None}


def report(settings, start: date | None = None, end: date | None = None, *, include_daily=True) -> dict:
    try:
        with connect(settings.historical_db, read_only=True) as db:
            db.execute("BEGIN")
            require_schema(db, HISTORICAL_SCHEMA_VERSION, "historical_unavailable")
            status = historical_status(db)
            result = {"hub": "MIA", "timezone": "America/New_York", "status": status}
            if start is not None and end is not None:
                days = (end - start).days + 1
                if not 1 <= days <= MAX_REPORT_DAYS:
                    raise ValueError("Use an inclusive range of 1–90 days.")
                first, last = start.isoformat(), end.isoformat()
                result.update(start=first, end=last, metrics=totals(db, first, last))
                if include_daily:
                    indexed = { (row["service_date"], row["metric_name"]): row["sequenced_value"]
                               for row in db.execute(
                        """SELECT service_date,metric_name,sequenced_value FROM daily_metrics
                           WHERE hub_code='MIA' AND service_date BETWEEN ? AND ?
                             AND sequenced_value IS NOT NULL""", (first, last),
                    )}
                    date_keys = [(start + timedelta(days=i)).isoformat() for i in range(days)]
                    result["days"] = [{"event_local_date": day, **{name: indexed.get((day, name), 0)
                                       for name in METRICS}} for day in date_keys]
    except sqlite3.Error:
        raise ExportError("historical_unavailable") from None
    status["source_coverage"] = coverage(settings.operational_db, status["watermark"])
    return result
