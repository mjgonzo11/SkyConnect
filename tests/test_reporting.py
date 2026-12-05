import csv
import hashlib
import importlib
import json
import sqlite3
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, time
from io import StringIO
from pathlib import Path
from uuid import uuid4

import httpx
import pytest

from skyconnect.config import Settings
from skyconnect.data.crew_demo import seed_crew_demo
from skyconnect.data.crew_scheduling import CrewScheduling
from skyconnect.data.database import connect, initialize
from skyconnect.data.flight_status import update_flight
from skyconnect.data.seed import seed
from skyconnect.events.bus import EventBus
from skyconnect.legacy.store import initialize as initialize_legacy
from skyconnect.private_api.auth import create_demo_credentials
from skyconnect.private_api.main import create_app
from skyconnect.reporting.__main__ import scheduled_period
from skyconnect.reporting.export import ExportError, export
from skyconnect.reporting.metrics import METRICS
from skyconnect.reporting.reports import report
from skyconnect.web.public_edge import create_edge

etl = importlib.import_module("skyconnect.reporting.export")
DAY = date(2026, 12, 4)
REPORT = "/api/v1/ops/reports"


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def settings(tmp_path):
    config = Settings(tmp_path)
    initialize(config)
    seed(config)
    seed_crew_demo(config)
    return config


def rows(path, table):
    with connect(path, read_only=True) as db:
        return [dict(row) for row in db.execute(f"SELECT * FROM {table} ORDER BY rowid")]


def flight(settings, status="delayed", version=1, flight_id="demo-245"):
    return update_flight(settings.operational_db, flight_id, {
        "request_id": str(uuid4()), "expected_version": version, "status": status,
        "reason": "Private booking AAA111", "estimated_departure_utc":
        "2026-12-10T16:30:00Z" if status == "delayed" else None,
    }, "operations", "ops.demo")


def crew(settings, action, revision=1, flight_id="demo-245", reporter=None, **fields):
    return CrewScheduling(settings).mutate(action, flight_id, "crew.demo" if reporter else "ops.demo", {
        "request_id": str(uuid4()), **({} if reporter else {"expected_revision": revision}), **fields,
    }, crew_id=reporter)


def fixed_clock():
    return datetime(2026, 12, 4, 18, tzinfo=UTC)


def publish(settings):
    return EventBus(settings.operational_db, clock=fixed_clock).step()


def night_date(settings):
    with connect(settings.operational_db) as db:
        db.execute("UPDATE bus_events SET occurred_at_utc='2026-12-05T00:30:00Z'")


def test_dual_migration_backfill_and_future_atomic_sequence(tmp_path):
    settings = Settings(tmp_path)
    initialize(settings, operational_version=4, historical_version=1)
    seed(settings)
    seed_crew_demo(settings)
    flight(settings)
    assert crew(settings, "auto", revision=2)[0] == 200
    published, delivered = publish(settings)
    assert published == delivered == 4
    names = ("flights", "crew_assignments", "outbox_events", "bus_events", "event_deliveries", "notifications",
             "crew_outbox_events", "flight_status_audit", "crew_scheduling_audit", "crew_scheduling_receipts")
    with connect(settings.operational_db) as db:
        db.execute("INSERT INTO notification_reads VALUES (1,'ops.demo','2026-12-04T12:00:00Z')")
    names += ("notification_reads",)
    before = {name: rows(settings.operational_db, name) for name in names}
    with connect(settings.historical_db) as db:
        db.execute("""INSERT INTO historical_events VALUES
                   ('v1:1',99,'flight.status_changed','MIA','2026-12-04T12:00:00Z','2026-12-04T13:00:00Z')""")
        db.execute("INSERT INTO daily_metrics VALUES ('MIA','2026-12-04','delay_events',19)")
    legacy = tmp_path / "legacy.sqlite3"
    initialize_legacy(legacy)
    legacy_hash = hashlib.sha256(legacy.read_bytes()).digest()
    initialize(settings)
    initialize(settings)
    assert {name: rows(settings.operational_db, name) for name in names} == before
    assert rows(settings.historical_db, "historical_events")[0]["producer"] is None
    assert rows(settings.historical_db, "daily_metrics")[0]["metric_value"] == 19
    assert hashlib.sha256(legacy.read_bytes()).digest() == legacy_hash
    for path, version in ((settings.operational_db, 5), (settings.historical_db, 2), (legacy, 1)):
        with connect(path, read_only=True) as db:
            assert db.execute("PRAGMA user_version").fetchone()[0] == version
            assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
            assert db.execute("PRAGMA foreign_key_check").fetchall() == []
    assert [(r["sequence"], r["event_id"]) for r in rows(settings.operational_db, "event_export_sequence")] == [
        (1, "crew:1"), (2, "crew:2"), (3, "crew:3"), (4, "flight:1"),
    ]
    flight(settings, status="scheduled", version=2)
    assert publish(settings) == (1, 1)
    assert rows(settings.operational_db, "event_export_sequence")[-1] == {"sequence": 5, "event_id": "flight:2"}
    night_date(settings)
    assert export(settings)["watermark"] == 5
    metrics = report(settings, DAY, DAY)
    assert metrics["metrics"]["delay_events"] == 1
    assert metrics["status"]["legacy_events_excluded"] == 1
    assert metrics["days"][0]["delay_events"] == 1
    assert next(item for item in rows(settings.historical_db, "daily_metrics")
                if item["metric_name"] == "delay_events")["metric_value"] == 19


def test_all_metrics_and_late_events_update_correct_miami_day(settings):
    assert crew(settings, "report", reporter="demo-c01", slot_id="demo-245-captain", reason="Private")[:1] == (200,)
    issue = rows(settings.operational_db, "crew_scheduling_issues")[0]["id"]
    assert crew(settings, "review", revision=2, issue_id=issue, state="resolved", reason="Reviewed")[0] == 200
    assert crew(settings, "auto", revision=3)[0] == 200
    assert crew(settings, "auto", flight_id="demo-371")[0] == 200
    assert crew(settings, "manual", revision=4, slot_id="demo-245-captain", crew_id="demo-c12",
                reason="Replace")[0] == 200
    rest = next(row for row in rows(settings.operational_db, "crew_scheduling_issues")
                if row["kind"] == "insufficient_rest")
    assert crew(settings, "review", revision=5, issue_id=rest["id"], state="resolved", reason="Reviewed")[0] == 200
    flight(settings)
    flight(settings, "scheduled", 2)
    flight(settings, "delayed", 3)
    flight(settings, flight_id="demo-371")
    assert publish(settings) == (15, 15)
    night_date(settings)
    assert export(settings, limit=2) == {"status": "succeeded", "accepted": 2, "rejected": 0, "watermark": 2}
    assert export(settings)["watermark"] == 15
    assert export(settings)["accepted"] == 0
    expected = dict(zip(METRICS, (4, 3, 2, 0, 3, 1, 3, 1, 1, 2)))
    assert report(settings, DAY, DAY)["metrics"] == expected
    flight(settings, "cancelled", 4)
    publish(settings)
    with connect(settings.operational_db) as db:
        db.execute("UPDATE bus_events SET occurred_at_utc='2026-12-04T04:55:00Z' WHERE id='flight:5'")
    export(settings)
    previous = DAY.fromordinal(DAY.toordinal() - 1)
    result = report(settings, previous, DAY)
    assert result["days"][0]["cancellation_events"] == 1 and result["days"][1]["cancellation_events"] == 0
    assert result["metrics"]["flight_status_updates"] == 5
    assert len(rows(settings.historical_db, "historical_events")) == 16


def test_period_distinct_is_not_sum_of_daily_distincts(settings):
    flight(settings)
    flight(settings, "scheduled", 2)
    flight(settings, "delayed", 3)
    publish(settings)
    with connect(settings.operational_db) as db:
        db.execute("UPDATE bus_events SET occurred_at_utc='2026-12-05T04:59:59Z'")
        db.execute("UPDATE bus_events SET occurred_at_utc='2026-12-05T05:00:00Z' WHERE id='flight:3'")
    export(settings)
    result = report(settings, DAY, date(2026, 12, 5))
    assert [row["distinct_delayed_flights"] for row in result["days"]] == [1, 1]
    assert result["metrics"]["distinct_delayed_flights"] == 1
    assert result["metrics"]["delay_events"] == 2


@pytest.mark.parametrize(("utc", "expected"), (
    ("2026-03-08T04:59:59Z", "2026-03-07"),
    ("2026-03-08T05:00:00Z", "2026-03-08"),
    ("2026-03-08T07:00:00Z", "2026-03-08"),
    ("2026-11-01T05:30:00Z", "2026-11-01"),
    ("2026-11-01T06:30:00Z", "2026-11-01"),
))
def test_miami_dst_occurrence_dates(settings, utc, expected):
    flight(settings)
    publish(settings)
    with connect(settings.operational_db) as db:
        db.execute("UPDATE bus_events SET occurred_at_utc=?", (utc,))
    export(settings)
    assert rows(settings.historical_db, "historical_events")[0]["event_local_date"] == expected


def test_rejections_and_allowlisted_facts_are_atomic(settings):
    flight(settings)
    flight(settings, "scheduled", 2)
    flight(settings, "delayed", 3)
    flight(settings, flight_id="demo-371")
    publish(settings)
    with connect(settings.operational_db) as db:
        db.execute("UPDATE bus_events SET validation_error='Private secret' WHERE id='flight:1'")
        db.execute("UPDATE bus_events SET event_type='unknown' WHERE id='flight:2'")
        db.execute("UPDATE bus_events SET occurred_at_utc='invalid' WHERE id='flight:3'")
        db.execute("UPDATE bus_events SET payload_json=? WHERE id='flight:4'",
                   (json.dumps({"status": "delayed", "booking": "AAA111", "crew_ids": ["demo-c01"]}),))
    result = export(settings)
    assert result == {"status": "succeeded", "accepted": 1, "rejected": 3, "watermark": 4}
    rejected = rows(settings.historical_db, "historical_rejections")
    assert [item["rejection_code"] for item in rejected] == [
        "bus_validation_failed", "unsupported_type", "invalid_timestamp",
    ]
    payload = json.dumps([rejected, rows(settings.historical_db, "historical_events")])
    assert not any(secret in payload for secret in ("AAA111", "demo-c01", "Private secret", "ops.demo"))


def test_reporting_excludes_non_miami_flights_and_v2_rejects_negative_values(settings):
    with connect(settings.operational_db) as db:
        db.execute("""INSERT INTO flights
                      (id,flight_number,origin_code,destination_code,scheduled_departure_utc,
                       scheduled_arrival_utc,status)
                      VALUES ('away','SC999','ATL','SJU','2026-12-10T14:30:00Z',
                              '2026-12-10T16:30:00Z','scheduled')""")
        db.execute("""INSERT INTO bus_events
                      (id,producer,producer_id,event_type,flight_id,stream_position,occurred_at_utc,
                       published_at_utc,payload_json)
                      VALUES ('flight:99','flight',99,'flight.status_changed','away',2,
                              '2026-12-04T12:00:00Z','2026-12-04T12:00:00Z','{"status":"delayed"}')""")
    assert export(settings)["rejected"] == 1
    assert rows(settings.historical_db, "historical_rejections")[0]["rejection_code"] == "outside_hub"
    with connect(settings.historical_db) as db:
        with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
            db.execute("""INSERT INTO daily_metrics (hub_code,service_date,metric_name,metric_value,sequenced_value)
                          VALUES ('MIA','2026-12-04','delay_events',0,-1)""")


def test_export_rollback_recovery_and_abandoned_run(settings, monkeypatch):
    flight(settings)
    publish(settings)
    with connect(settings.historical_db) as db:
        db.execute("""INSERT INTO export_runs
                   (id,started_at_utc,high_watermark,status) VALUES ('old','2026-12-01T00:00:00Z',0,'running')""")
        db.execute("""CREATE TRIGGER fail_metrics BEFORE INSERT ON daily_metrics
                   BEGIN SELECT RAISE(ABORT,'sensitive SQLite failure'); END""")
    with pytest.raises(ExportError, match="could not be committed"):
        export(settings)
    assert rows(settings.historical_db, "historical_events") == []
    status = report(settings)["status"]
    assert status["watermark"] == 0 and status["latest_run"]["failure_code"] == "historical_write_failed"
    assert rows(settings.historical_db, "export_runs")[0]["failure_code"] == "interrupted"
    with connect(settings.historical_db) as db:
        db.execute("DROP TRIGGER fail_metrics")
    original = etl.store_batch

    def interrupted(*args):
        original(*args)
        raise KeyboardInterrupt

    with monkeypatch.context() as patch:
        patch.setattr(etl, "store_batch", interrupted)
        with pytest.raises(ExportError, match="interrupted"):
            export(settings)
    assert rows(settings.historical_db, "daily_metrics") == []
    assert report(settings)["status"]["watermark"] == 0
    assert export(settings)["watermark"] == 1


@pytest.mark.parametrize("legacy_conflict", ["watermark", "sequence", "id"])
def test_unsafe_legacy_reconciliation_fails_explicitly(settings, legacy_conflict):
    flight(settings)
    publish(settings)
    with connect(settings.historical_db) as db:
        if legacy_conflict == "watermark":
            db.execute("""INSERT INTO export_runs
                       (id,started_at_utc,completed_at_utc,high_watermark,status)
                       VALUES ('old','2026-12-01T00:00:00Z','2026-12-01T00:00:00Z',1,'succeeded')""")
        else:
            db.execute("""INSERT INTO historical_events
                       (event_id,source_sequence,event_type,hub_code,occurred_at_utc,recorded_at_utc)
                       VALUES (?,?,'flight.status_changed','MIA','2026-12-01T00:00:00Z','2026-12-01T00:00:00Z')""",
                       ("flight:1" if legacy_conflict == "id" else "old:1", 1 if legacy_conflict == "sequence" else 99))
    with pytest.raises(ExportError) as caught:
        export(settings)
    assert caught.value.code == ("legacy_watermark" if legacy_conflict == "watermark" else "sequence_conflict")
    assert report(settings)["status"]["watermark"] == 0


def test_concurrent_local_exports_serialize(settings):
    flight(settings)
    publish(settings)
    with ThreadPoolExecutor(max_workers=2) as workers:
        results = list(workers.map(lambda _: export(settings), range(2)))
    assert sorted(item["accepted"] for item in results) == [0, 1]
    assert report(settings)["status"]["watermark"] == 1


def test_publish_after_snapshot_waits_for_next_export(settings, monkeypatch):
    flight(settings)
    publish(settings)
    original = etl.extract

    def after_snapshot(*args):
        batch = original(*args)
        flight(settings, flight_id="demo-371")
        publish(settings)
        return batch

    with monkeypatch.context() as patch:
        patch.setattr(etl, "extract", after_snapshot)
        assert export(settings)["watermark"] == 1
    assert report(settings)["status"]["source_coverage"]["awaiting_export"] == 1
    assert export(settings)["watermark"] == 2


def test_nightly_schedule_restart_and_manual_are_independent(settings, monkeypatch, capsys):
    assert scheduled_period(datetime(2026, 3, 8, 6, tzinfo=UTC), time(2, 30)) == "2026-03-07"
    assert scheduled_period(datetime(2026, 3, 8, 7, tzinfo=UTC), time(2, 30)) == "2026-03-08"
    for hour in (5, 6):
        assert scheduled_period(datetime(2026, 11, 1, hour, 30, tzinfo=UTC), time(1, 30)) == "2026-11-01"
    assert scheduled_period(datetime(2026, 11, 1, 6, 5, tzinfo=UTC), time(1, 30)) == "2026-11-01"
    export(settings)
    flight(settings)
    publish(settings)
    cli = importlib.import_module("skyconnect.reporting.__main__")
    monkeypatch.setattr(cli, "utc_now", fixed_clock)
    monkeypatch.setenv("SKYCONNECT_DATA_DIR", str(settings.data_dir))
    monkeypatch.setattr(sys, "argv", ["reporting", "run", "--once"])
    cli.main()
    assert json.loads(capsys.readouterr().out)["accepted"] == 1
    flight(settings, flight_id="demo-371")
    publish(settings)
    cli.main()
    assert json.loads(capsys.readouterr().out)["status"] == "already_exported"
    assert report(settings)["status"]["source_coverage"]["awaiting_export"] == 1


async def login(client, username, passwords):
    response = await client.post("/api/v1/auth/login", json={"username": username, "password": passwords[username]})
    assert response.status_code == 200


def client(app):
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://127.0.0.1")


@pytest.mark.anyio
async def test_report_authorization_zero_rows_csv_and_range(settings):
    passwords = create_demo_credentials(settings.credentials_file)
    query = "?start=2026-12-04&end=2026-12-05"
    async with client(create_app(settings)) as http:
        assert (await http.get(REPORT + "/daily" + query)).status_code == 401
        for role in ("crew.demo", "gate.demo"):
            await login(http, role, passwords)
            assert (await http.get(REPORT + "/status")).status_code == 403
            assert (await http.get(REPORT + "/daily.csv" + query)).status_code == 403
        await login(http, "ops.demo", passwords)
        assert (await http.get(REPORT + "/status")).json()["status"]["ever_exported"] is False
        empty = (await http.get(REPORT + "/daily" + query)).json()
        assert empty["metrics"] == dict.fromkeys(METRICS, 0)
        assert len(empty["days"]) == 2
        for dates in ("start=2026-02-30&end=2026-03-01", "start=2026-01-01&end=2026-04-02",
                      "start=2026-12-05&end=2026-12-04"):
            assert (await http.get(REPORT + "/daily?" + dates)).status_code == 422
        flight(settings)
        publish(settings)
        night_date(settings)
        export(settings)
        result = (await http.get(REPORT + "/daily" + query)).json()
        assert result["metrics"]["delay_events"] == 1 and result["status"]["ever_exported"] is True
        summary = (await http.get(REPORT + "/summary" + query)).json()
        assert summary["metrics"] == result["metrics"] and "days" not in summary
        csv_response = await http.get(REPORT + "/daily.csv" + query)
        assert csv_response.headers["cache-control"] == "no-store"
        assert csv_response.content.startswith(b"\xef\xbb\xbf")
        csv_rows = list(csv.DictReader(StringIO(csv_response.content.decode("utf-8-sig"))))
        assert csv_rows == [{key: str(value) for key, value in row.items()} for row in result["days"]]
        assert "AAA111" not in csv_response.text
    async with client(create_edge(settings)) as edge:
        assert (await edge.get(REPORT + "/status")).status_code == 404


@pytest.mark.anyio
async def test_reporting_outages_do_not_block_operations(settings):
    passwords = create_demo_credentials(settings.credentials_file)
    history_hold = settings.data_dir / "isolated-history.sqlite3"
    settings.historical_db.rename(history_hold)
    async with client(create_app(settings)) as http:
        assert (await http.get("/api/v1/public/flights")).status_code == 200
        assert (await http.get("/api/v1/health/operations-ready")).status_code == 200
        assert (await http.get("/api/v1/health/ready")).status_code == 503
        await login(http, "crew.demo", passwords)
        assert (await http.get("/api/v1/crew/me/schedule")).status_code == 200
        await login(http, "gate.demo", passwords)
        assert (await http.get("/api/v1/gate/operations")).status_code == 200
        await login(http, "ops.demo", passwords)
        assert (await http.get(REPORT + "/status")).status_code == 503
        payload = {"request_id": str(uuid4()), "expected_version": 1, "status": "delayed",
                   "estimated_departure_utc": "2026-12-10T16:30:00Z", "reason": "Fixture"}
        assert (await http.patch("/api/v1/ops/flights/demo-245/status", json=payload)).status_code == 200
        revision = {"request_id": str(uuid4()), "expected_revision": 2}
        assert (await http.post("/api/v1/ops/flights/demo-245/crew/schedule", json=revision)).status_code == 200
        assert publish(settings)[0] == 4
        assert (await http.get("/api/v1/ops/notifications")).status_code == 200
    assert not settings.historical_db.exists()
    history_hold.rename(settings.historical_db)
    export(settings)
    operational_hold = Path(settings.data_dir, "isolated-ops.sqlite3")
    settings.operational_db.rename(operational_hold)
    assert report(settings)["status"]["source_coverage"] == {
        "awaiting_export": None, "awaiting_publication": None,
    }
    assert report(settings)["status"]["historical_events"] == 4
    with pytest.raises(ExportError, match="Operational export source"):
        export(settings)
    assert report(settings)["status"]["watermark"] == 4
