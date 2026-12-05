import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import httpx
import pytest

from skyconnect.config import Settings
from skyconnect.data.crew_demo import seed_crew_demo
from skyconnect.data.crew_scheduling import CrewScheduling
from skyconnect.data.database import connect, initialize
from skyconnect.data.flight_status import update_flight
from skyconnect.data.seed import seed
from skyconnect.events.bus import EventBus, Policy
from skyconnect.events.__main__ import main as dispatcher_cli
from skyconnect.legacy.store import initialize as initialize_legacy
from skyconnect.private_api import auth
from skyconnect.private_api import demo_accounts
from skyconnect.private_api.main import create_app
from skyconnect.web.public_edge import create_edge


class Clock:
    value = datetime(2026, 12, 4, 12, tzinfo=UTC)

    def __call__(self):
        return self.value

    def advance(self, seconds):
        self.value += timedelta(seconds=seconds)


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def setup(tmp_path):
    settings = Settings(tmp_path)
    initialize(settings)
    seed(settings)
    seed_crew_demo(settings)
    return settings


def records(settings, table):
    with connect(settings.operational_db, read_only=True) as db:
        return [dict(row) for row in db.execute(f"SELECT * FROM {table} ORDER BY rowid")]


def flight(settings, id="demo-245", version=1, status="delayed"):
    return update_flight(settings.operational_db, id, {
        "request_id": str(uuid4()), "expected_version": version, "status": status,
        "reason": "Example private reason", "estimated_departure_utc":
        "2026-12-10T16:30:00Z" if status == "delayed" else None,
    }, "operations", "ops.demo")


def crew(settings, action, id="demo-245", revision=1, reporter=None, **fields):
    return CrewScheduling(settings).mutate(action, id, "crew.demo" if reporter else "ops.demo", {
        "request_id": str(uuid4()), **({} if reporter else {"expected_revision": revision}), **fields,
    }, crew_id=reporter)


def test_v3_migration_preserves_both_sources_and_omits_unknown_historical_crew(tmp_path):
    settings = Settings(tmp_path)
    initialize(settings, operational_version=3, historical_version=1)
    seed(settings)
    seed_crew_demo(settings)
    flight(settings)
    assert crew(settings, "auto", revision=2)[0] == 200
    legacy = tmp_path / "legacy.sqlite3"
    initialize_legacy(legacy)
    tables = ("flights", "outbox_events", "flight_status_audit", "crew_assignments",
              "crew_outbox_events", "crew_scheduling_audit", "crew_scheduling_receipts")
    initial = {table: records(settings, table) for table in tables}
    initialize(settings, operational_version=4, historical_version=1)
    initialize(settings, operational_version=4, historical_version=1)
    assert {table: records(settings, table) for table in tables} == initial
    for path, version in ((settings.operational_db, 4), (settings.historical_db, 1), (legacy, 1)):
        with connect(path, read_only=True) as db:
            assert db.execute("PRAGMA user_version").fetchone()[0] == version
            assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
            assert db.execute("PRAGMA foreign_key_check").fetchall() == []
    EventBus(settings.operational_db).step()
    rows = records(settings, "notifications")
    assert {row["audience"] for row in rows if row["event_id"] == "flight:1"} == {"public", "gate", "operations"}
    assert any(row["category"] == "rest_violation_detected" and row["recipient"] == "demo-c01" for row in rows)


def test_event_time_recipients_and_source_identity(setup):
    flight(setup)
    assert crew(setup, "manual", revision=2, slot_id="demo-245-captain", crew_id="demo-c12",
                reason="Private reason containing booking MIA001")[0] == 200
    bus = EventBus(setup.operational_db)
    assert bus.step() == (2, 2)
    assert bus.step() == (0, 0)
    assert {row["id"] for row in records(setup, "bus_events")} == {"flight:1", "crew:1"}
    rows = records(setup, "notifications")
    assert {(row["audience"], row["recipient"]) for row in rows if row["event_id"] == "flight:1"} == {
        ("public", ""), ("gate", ""), ("operations", ""), ("crew", "demo-c01"),
    }
    assert {(row["audience"], row["recipient"]) for row in rows if row["event_id"] == "crew:1"} == {
        ("operations", ""), ("crew", "demo-c01"), ("crew", "demo-c12"),
    }
    indexed = {row["recipient"]: row["message"] for row in rows if row["event_id"] == "crew:1"}
    assert "removed" in indexed["demo-c01"] and "assigned" in indexed["demo-c12"]
    assert "MIA001" not in json.dumps(rows) and "private reason" not in json.dumps(rows).lower()


def test_issue_routes_and_crew_stream_order_with_equal_times(setup):
    assert crew(setup, "report", reporter="demo-c01", slot_id="demo-245-captain",
                reason="Personal scheduling detail")[0] == 200
    issue_id = records(setup, "crew_scheduling_issues")[0]["id"]
    assert crew(setup, "review", revision=2, issue_id=issue_id, state="acknowledged", reason="Review")[0] == 200
    assert crew(setup, "review", revision=3, issue_id=issue_id, state="resolved", reason="Resolution")[0] == 200
    assert crew(setup, "auto", revision=4)[0] == 200
    assert crew(setup, "auto", id="demo-371")[0] == 200
    with connect(setup.operational_db) as db:
        db.execute("UPDATE crew_outbox_events SET occurred_at_utc='2026-12-04T12:00:00Z'")
    bus = EventBus(setup.operational_db)
    published, attempted = bus.step()
    assert published == attempted == len(records(setup, "crew_outbox_events"))
    rows = records(setup, "notifications")
    shortage_events = {row["event_id"] for row in rows if row["title"] == "Staffing shortage"}
    assert len(shortage_events) == 3
    assert all(row["audience"] == "operations" for row in rows if row["event_id"] in shortage_events)
    assert {row["audience"] for row in rows} == {"operations", "crew"}
    types = [row["category"] for row in rows if row["audience"] == "operations"][:4]
    assert types == ["scheduling_issue_reported", "scheduling_issue_acknowledged",
                     "scheduling_issue_resolved", "rest_violation_detected"]
    assert "Personal scheduling detail" not in json.dumps(rows)


def test_publication_bounded_and_recovers_after_interrupted_delivery(setup, monkeypatch):
    flight(setup)
    flight(setup, id="demo-371")
    bus = EventBus(setup.operational_db, Policy(batch=1))
    assert bus.publish() == 1
    assert len(records(setup, "event_deliveries")) == 1
    assert records(setup, "notifications") == []
    original = bus._create_notifications

    def interrupted(*args):
        original(*args)
        raise KeyboardInterrupt

    monkeypatch.setattr(bus, "_create_notifications", interrupted)
    with pytest.raises(KeyboardInterrupt):
        bus.deliver_one()
    assert records(setup, "notifications") == []
    assert records(setup, "event_deliveries")[0]["state"] == "pending"
    recovered = EventBus(setup.operational_db, Policy(batch=1))
    assert recovered.step() == (1, 1)
    assert recovered.step() == (0, 1)
    assert recovered.step() == (0, 0)
    assert len(records(setup, "notifications")) == 7


def test_concurrent_dispatchers_do_not_duplicate_effects(setup):
    flight(setup)
    flight(setup, id="demo-371")
    with ThreadPoolExecutor(max_workers=2) as workers:
        results = list(workers.map(lambda _: EventBus(setup.operational_db).step(), range(2)))
    assert sum(published for published, _ in results) == sum(delivered for _, delivered in results) == 2
    assert len(records(setup, "notifications")) == 7
    assert all(row["attempts"] == 1 for row in records(setup, "event_deliveries"))


def test_once_cli_and_masked_account_setup(setup, monkeypatch, capsys):
    monkeypatch.setenv("SKYCONNECT_DATA_DIR", str(setup.data_dir))
    monkeypatch.setattr(demo_accounts.getpass, "getpass", lambda _: "temporary-fictional-password")
    monkeypatch.setattr(sys, "argv", ["demo_accounts", "--prompt"])
    demo_accounts.main()
    output = capsys.readouterr().out
    assert "Local demo accounts created." in output
    assert "temporary-fictional-password" not in output + setup.credentials_file.read_text()
    flight(setup)
    monkeypatch.setattr(sys, "argv", ["skyconnect.events", "once"])
    dispatcher_cli()
    assert "Published 1; delivery attempts 1" in capsys.readouterr().out
    dispatcher_cli()
    assert "Published 0; delivery attempts 0" in capsys.readouterr().out


def test_retry_order_dead_letter_replay_and_unrelated_progress(setup):
    flight(setup)
    flight(setup, version=2, status="scheduled")
    flight(setup, id="demo-371")
    clock = Clock()
    policy = Policy(max_attempts=2)
    with connect(setup.operational_db) as db:
        db.execute("""CREATE TRIGGER reject_gate BEFORE INSERT ON notifications
                      WHEN NEW.audience='gate' AND NEW.event_id='flight:1'
                      BEGIN SELECT RAISE(ABORT, 'private diagnostic'); END""")
        db.execute("UPDATE outbox_events SET occurred_at_utc='2026-12-04T12:00:00Z'")
    bus = EventBus(setup.operational_db, policy, clock)
    assert bus.step() == (3, 2)
    deliveries = {row["event_id"]: row for row in records(setup, "event_deliveries")}
    assert deliveries["flight:2"]["state"] == "pending"
    assert deliveries["flight:3"]["state"] == "completed"
    assert all(row["event_id"] != "flight:1" for row in records(setup, "notifications"))
    assert deliveries["flight:1"]["eligible_at"] == clock().timestamp() + 1
    assert "private diagnostic" not in json.dumps(bus.failed())
    restarted = EventBus(setup.operational_db, policy, clock)
    assert restarted.step() == (0, 0)
    clock.advance(1)
    assert restarted.step() == (0, 2)
    assert restarted.failed()[0]["state"] == "dead"
    with connect(setup.operational_db) as db:
        db.execute("DROP TRIGGER reject_gate")
    assert restarted.replay("flight:1") is True
    assert restarted.replay("flight:1") is False
    assert restarted.step() == (0, 1)
    assert restarted.step() == (0, 0)
    rows = records(setup, "notifications")
    assert len(rows) == len({(row["event_id"], row["audience"], row["recipient"]) for row in rows}) == 11
    flight_row = next(row for row in records(setup, "flights") if row["id"] == "demo-245")
    assert flight_row["status"] == "scheduled" and flight_row["version"] == 3
    restored = records(setup, "event_deliveries")[0]
    assert restored["attempts"] == 3 and restored["replay_count"] == 1


@pytest.mark.parametrize(("event_type", "payload"), [
    ("flight.unknown", "{}"),
    ("flight.status_changed", '{"status":["invalid"]}'),
    ("flight.status_changed", '{"status":"delayed","estimated_departure_utc":"broken"}'),
])
def test_invalid_outbox_is_dead_and_not_replayable(setup, event_type, payload):
    flight(setup)
    flight(setup, id="demo-371")
    with connect(setup.operational_db) as db:
        db.execute("UPDATE outbox_events SET event_type=?,payload_json=? WHERE id=1", (event_type, payload))
    bus = EventBus(setup.operational_db)
    assert bus.step() == (2, 2)
    failed = bus.failed()[0]
    assert (failed["state"], failed["failure_kind"], failed["attempts"]) == ("dead", "permanent", 1)
    assert bus.replay("flight:1") is False
    assert {row["event_id"] for row in records(setup, "notifications")} == {"flight:2"}


def http_client(app):
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://127.0.0.1")


async def login(client, passwords, user):
    result = await client.post("/api/v1/auth/login", json={"username": user, "password": passwords[user]})
    assert result.status_code == 200


@pytest.mark.anyio
async def test_roles_reads_and_personal_read_state_across_restart(setup, monkeypatch):
    monkeypatch.setitem(auth.DEMO_USERS, "ops.other", ("operations", None))
    monkeypatch.setitem(auth.DEMO_USERS, "crew.other", ("crew", "demo-c12"))
    passwords = auth.create_demo_credentials(setup.credentials_file)
    flight(setup)
    assert crew(setup, "report", reporter="demo-c01", slot_id="demo-245-captain", reason="Private")[0] == 200
    assert EventBus(setup.operational_db).step() == (2, 2)
    public_path = "/api/v1/public/notifications"
    ops_path = "/api/v1/ops/notifications"
    crew_path = "/api/v1/crew/notifications"
    gate_path = "/api/v1/gate/notifications"
    async with http_client(create_app(setup)) as client:
        public = (await client.get(public_path)).json()["notifications"]
        assert len(public) == 1 and public[0]["category"] == "flight_status"
        assert set(public[0]) == {
            "id", "category", "flight_number", "title", "message", "occurred_at_utc", "created_at_utc",
        }
        assert (await client.get(ops_path)).status_code == 401
        assert (await client.get(public_path + "?limit=101")).status_code == 422
        await login(client, passwords, "ops.demo")
        limited = await client.get(ops_path + "?limit=1")
        assert limited.headers["cache-control"] == "no-store"
        assert len(limited.json()["notifications"]) == 1
        full = (await client.get(ops_path)).json()["notifications"]
        assert len(full) == 2
        order = [(row["occurred_at_utc"], row["id"]) for row in full]
        assert order == sorted(order, reverse=True)
        id = full[0]["id"]
        for _ in range(2):
            assert (await client.post(f"{ops_path}/{id}/read")).status_code == 204
        await login(client, passwords, "crew.demo")
        private = (await client.get(crew_path)).json()["notifications"]
        assert len(private) == 2
        assert (await client.get(ops_path)).status_code == 403
        crew_id = private[0]["id"]
        await login(client, passwords, "crew.other")
        assert (await client.get(crew_path)).json()["notifications"] == []
        assert (await client.post(f"{crew_path}/{crew_id}/read")).status_code == 404
        await login(client, passwords, "gate.demo")
        gate = (await client.get(gate_path)).json()["notifications"]
        assert len(gate) == 1 and gate[0]["category"] == "flight_status"
        assert (await client.post(f"{gate_path}/{crew_id}/read")).status_code == 404
    async with http_client(create_app(setup)) as client:
        await login(client, passwords, "ops.demo")
        assert (await client.get(ops_path)).json()["notifications"][0]["read"] is True
        await login(client, passwords, "ops.other")
        assert (await client.get(ops_path)).json()["notifications"][0]["read"] is False
    assert len(records(setup, "notification_reads")) == 1
    async with http_client(create_edge(setup)) as edge:
        assert (await edge.get(crew_path)).status_code == 404
        assert (await edge.post(f"{ops_path}/{id}/read")).status_code == 404


@pytest.mark.anyio
async def test_operational_api_works_without_dispatcher_and_old_feed_stays_available(setup):
    passwords = auth.create_demo_credentials(setup.credentials_file)
    path = "/api/v1/public/notifications"
    async with http_client(create_app(setup)) as client:
        await login(client, passwords, "ops.demo")
        payload = {"request_id": str(uuid4()), "expected_version": 1, "status": "delayed",
                   "reason": "Fictional delay", "estimated_departure_utc": "2026-12-10T15:30:00Z"}
        response = await client.patch("/api/v1/ops/flights/demo-245/status", json=payload)
        assert response.status_code == 200
        assert len(records(setup, "outbox_events")) == 1
        assert (await client.get(path)).json()["notifications"] == []
        assert EventBus(setup.operational_db).step() == (1, 1)
        assert len((await client.get(path)).json()["notifications"]) == 1
        payload.update(request_id=str(uuid4()), expected_version=2, status="scheduled", estimated_departure_utc=None)
        assert (await client.patch("/api/v1/ops/flights/demo-245/status", json=payload)).status_code == 200
        assert len(records(setup, "outbox_events")) == 2
        assert len((await client.get(path)).json()["notifications"]) == 1
        assert EventBus(setup.operational_db).step() == (1, 1)
        assert len((await client.get(path)).json()["notifications"]) == 2
