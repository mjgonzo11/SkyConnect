import hashlib
import json
import socket
import time
from contextlib import contextmanager
from dataclasses import replace
from datetime import UTC, datetime
from threading import Thread
from uuid import uuid4

import httpx
import pytest
import uvicorn
from fastapi import FastAPI
from fastapi.responses import JSONResponse

from skyconnect.config import Settings
from skyconnect.data import flight_status
from skyconnect.data.database import connect, initialize
from skyconnect.data.seed import seed
from skyconnect.legacy.__main__ import create_key, seed as legacy_seed
from skyconnect.legacy.main import create_app as create_legacy
from skyconnect.legacy.store import initialize as initialize_legacy
from skyconnect.private_api.auth import create_demo_credentials
from skyconnect.private_api.main import create_app
from skyconnect.web.public_edge import create_edge

OPERATIONS = "/api/v1/gate/operations"
SEATS = "/api/v1/gate/flights/demo-245/inventory"
BOOKING = "/api/v1/gate/itinerary"
LEGACY_SEATS = "/api/v1/inventory/demo-245"


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def setup(tmp_path):
    settings = Settings(tmp_path / "skyconnect")
    initialize(settings)
    seed(settings)
    passwords = create_demo_credentials(settings.credentials_file)
    create_key(settings.legacy_key_file)
    legacy_path = tmp_path / "legacy" / "reservations.sqlite3"
    initialize_legacy(legacy_path)
    legacy_seed(legacy_path)
    return settings, passwords, legacy_path


@contextmanager
def server(app):
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
        runner = uvicorn.Server(uvicorn.Config(app, access_log=False, ws="none", log_level="error"))
        worker = Thread(target=runner.run, kwargs={"sockets": [listener]}, daemon=True)
        worker.start()
        try:
            deadline = time.monotonic() + 5
            while not runner.started and worker.is_alive() and time.monotonic() < deadline:
                time.sleep(.01)
            assert runner.started, "Loopback service did not start"
            yield port
        finally:
            runner.should_exit = True
            worker.join(5)
            assert not worker.is_alive(), "Loopback service did not stop"


@pytest.fixture
def legacy_port(setup):
    settings, _, legacy_path = setup
    with server(create_legacy(legacy_path, settings.legacy_key_file)) as port:
        yield port


def private(settings, app_factory=create_app):
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app_factory(settings)), base_url="http://127.0.0.1",
    )


async def login(client, passwords, username="gate.demo"):
    response = await client.post("/api/v1/auth/login", json={"username": username, "password": passwords[username]})
    assert response.status_code == 200


def test_legacy_initialization_preserves_owned_data_and_is_repeatable(setup):
    settings, _, legacy_path = setup
    captures = {path: hashlib.sha256(path.read_bytes()).digest()
                for path in (settings.operational_db, settings.historical_db)}
    initialize_legacy(legacy_path)
    legacy_seed(legacy_path)
    with connect(legacy_path, read_only=True) as db:
        assert db.execute("PRAGMA user_version").fetchone()[0] == 1
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
        assert db.execute("SELECT count(*) FROM bookings").fetchone()[0] == 7
        assert db.execute("SELECT count(*) FROM cabin_inventory").fetchone()[0] == 4
        assert db.execute("SELECT count(*) FROM sqlite_master WHERE name='flights'").fetchone()[0] == 0
    for path, digest in captures.items():
        assert hashlib.sha256(path.read_bytes()).digest() == digest
    with connect(settings.operational_db, read_only=True) as db:
        assert db.execute("SELECT count(*) FROM sqlite_master WHERE name='bookings'").fetchone()[0] == 0


def test_legacy_key_configuration_does_not_override_isolated_settings(tmp_path, monkeypatch):
    key = tmp_path / "configured.key"
    monkeypatch.setenv("SKYCONNECT_LEGACY_KEY_FILE", str(key))
    assert Settings.from_environment().legacy_key_file == key
    assert Settings(tmp_path).legacy_key_file == tmp_path / "legacy.key"


def test_manual_flight_writes_with_identical_clock_ticks_use_expected_version(setup, monkeypatch):
    settings, _, _ = setup

    class FixedClock(datetime):
        @classmethod
        def now(cls, tz):
            return cls(2026, 12, 4, 18, tzinfo=UTC).astimezone(tz)

    monkeypatch.setattr(flight_status, "datetime", FixedClock)
    first = {"request_id": str(uuid4()), "expected_version": 1, "status": "delayed",
             "estimated_departure_utc": "2026-12-10T15:30:00Z", "reason": "Fictional delay"}
    second = {**first, "request_id": str(uuid4()), "expected_version": 2,
              "status": "scheduled", "estimated_departure_utc": None}
    for command in (first, second):
        result = flight_status.update_flight(settings.operational_db, "demo-245", command, "operations", "ops.demo")
        assert result["flight"]["version"] == command["expected_version"] + 1
    feed = {**first, "request_id": str(uuid4()), "expected_version": 3,
            "observed_at_utc": "2026-12-04T18:00:00.000000Z"}
    with pytest.raises(flight_status.UpdateError, match="matches") as stale:
        flight_status.update_flight(settings.operational_db, "demo-245", feed, "simulated_feed", "fixture")
    assert stale.value.status == 409


def test_legacy_health_authentication_and_independent_http(setup, legacy_port):
    settings, _, _ = setup
    key = settings.legacy_key_file.read_text()
    url = f"http://127.0.0.1:{legacy_port}"
    with httpx.Client(base_url=url, trust_env=False) as client:
        assert client.get("/api/v1/health/live").json() == {"status": "ok"}
        assert client.get("/api/v1/health/ready").json() == {"status": "ready"}
        assert client.get(LEGACY_SEATS).status_code == 401
        assert client.get(LEGACY_SEATS, headers={"Authorization": "Bearer wrong"}).status_code == 401
        headers = {"Authorization": f"Bearer {key}"}
        assert client.get(LEGACY_SEATS, headers=headers).status_code == 200
        route = "/api/v1/itineraries/lookup"
        assert client.post(route, json={"reference": "MIA001"}).status_code == 401
        itinerary = client.post(route, json={"reference": "MIA001"}, headers=headers)
        assert itinerary.headers["cache-control"] == "no-store"
        assert [row["flight_number"] for row in itinerary.json()["segments"]] == ["SC245", "SC501"]
        assert client.post(route, json={"reference": "AWAY01"}, headers=headers).status_code == 404


def test_real_http_from_private_backend_to_legacy(setup, legacy_port):
    settings, passwords, _ = setup
    config = replace(settings, legacy_port=legacy_port)
    with server(create_app(config)) as private_port:
        with httpx.Client(base_url=f"http://127.0.0.1:{private_port}", trust_env=False) as client:
            assert client.post(
                "/api/v1/auth/login", json={"username": "gate.demo", "password": passwords["gate.demo"]},
            ).status_code == 200
            seats = client.get(SEATS)
            assert seats.status_code == 200
            assert seats.json()["available"] == 36
            itinerary = client.post(BOOKING, json={"reference": "MIAGT1"})
            assert itinerary.status_code == 200
            assert itinerary.json()["segments"][1]["gate"] == "D24"
    assert httpx.get(f"http://127.0.0.1:{legacy_port}/api/v1/health/ready", trust_env=False).status_code == 200


@pytest.mark.anyio
async def test_inventory_totals_sold_out_and_missing(setup, legacy_port):
    settings, passwords, _ = setup
    with connect(settings.operational_db) as db:
        db.execute("""INSERT INTO flights (id, flight_number, origin_code, destination_code,
                      scheduled_departure_utc, scheduled_arrival_utc, status)
                      VALUES ('demo-777','SC777','MIA','ATL',
                              '2026-12-10T15:00:00Z','2026-12-10T17:00:00Z','scheduled')""")
    async with private(replace(settings, legacy_port=legacy_port)) as client:
        await login(client, passwords)
        seats = await client.get(SEATS)
        data = seats.json()
        assert seats.headers["cache-control"] == "no-store"
        assert (data["capacity"], data["reserved"], data["available"]) == (180, 144, 36)
        assert [row["available"] for row in data["cabins"]] == [6, 30]
        assert data["source"] == "legacy_reservations" and data["retrieved_at"]
        empty = await client.get(SEATS.replace("245", "371"))
        assert empty.status_code == 200 and empty.json()["available"] == 0
        assert (await client.get(SEATS.replace("245", "777"))).status_code == 404


@pytest.mark.anyio
async def test_ordered_itinerary_scope_and_connection_boundaries(setup, legacy_port):
    settings, passwords, _ = setup
    async with private(replace(settings, legacy_port=legacy_port)) as client:
        await login(client, passwords)
        for reference, state, gap in (
            ("mia001", "sufficient", 45), ("TIGHT1", "requires_review", 25),
            ("MISSED", "potentially_missed", -25), ("NODATA", "cannot_assess", None),
        ):
            result = await client.post(BOOKING, json={"reference": reference})
            assert result.status_code == 200
            assert result.headers["cache-control"] == "no-store"
            data = result.json()
            assert [row["sequence"] for row in data["segments"]] == [1, 2]
            assert [row["source"] for row in data["segments"]] == ["skyconnect", "legacy_schedule"]
            assert data["segments"][1]["status"] is None
            assert (data["connections"][0]["state"], data["connections"][0]["minutes"]) == (state, gap)
        single = await client.post(BOOKING, json={"reference": "MIA002"})
        assert single.json()["connections"] == []
        for reference in ("AWAY01", "ABSENT"):
            assert (await client.post(BOOKING, json={"reference": reference})).status_code == 404
        invalid = await client.post(BOOKING, json={"reference": "??"})
        assert invalid.status_code == 422 and "Invalid booking reference" in invalid.json()["detail"]


@pytest.mark.anyio
async def test_delayed_inbound_needs_arrival_estimate_and_cancelled_connection(setup, legacy_port):
    settings, passwords, _ = setup
    async with private(replace(settings, legacy_port=legacy_port)) as client:
        await login(client, passwords)
        for status, arrival, expected in (
            ("delayed", None, "cannot_assess"),
            ("delayed", "2026-12-10T16:55:00Z", "requires_review"),
            ("cancelled", None, "potentially_missed"),
        ):
            with connect(settings.operational_db) as db:
                db.execute(
                    "UPDATE flights SET status=?, estimated_departure_utc=?, estimated_arrival_utc=? WHERE id='demo-245'",
                    (status, "2026-12-10T15:00:00Z", arrival),
                )
            result = await client.post(BOOKING, json={"reference": "MIA001"})
            assert result.json()["connections"][0]["state"] == expected


@pytest.mark.anyio
async def test_missing_operational_data_and_inconsistent_itinerary(setup, legacy_port):
    settings, passwords, legacy_path = setup
    async with private(replace(settings, legacy_port=legacy_port)) as client:
        await login(client, passwords)
        with connect(legacy_path) as db:
            db.execute("UPDATE flight_inventory SET operational_id='missing-op' WHERE id='l245'")
        result = await client.post(BOOKING, json={"reference": "MIA001"})
        assert result.json()["segments"][0]["source"] == "operational_unavailable"
        assert result.json()["connections"][0]["state"] == "cannot_assess"
        with connect(legacy_path) as db:
            db.execute("UPDATE itinerary_segments SET sequence=3 WHERE reference='MIA001' AND sequence=2")
        result = await client.post(BOOKING, json={"reference": "MIA001"})
        assert "out of order" in result.json()["connections"][0]["detail"]


@pytest.mark.anyio
async def test_gate_only_access_public_isolation_and_aggregate_staffing(setup, legacy_port):
    settings, passwords, _ = setup
    config = replace(settings, legacy_port=legacy_port)
    async with private(config) as client:
        for name, code in ((None, 401), ("crew.demo", 403), ("ops.demo", 403)):
            if name:
                await login(client, passwords, name)
            assert (await client.get(OPERATIONS)).status_code == code
            assert (await client.get(SEATS)).status_code == code
            assert (await client.post(BOOKING, json={"reference": "MIA001"})).status_code == code
        await login(client, passwords)
        gate = (await client.get(OPERATIONS)).json()["flights"][0]
        assert (gate["staffed_slots"], gate["required_slots"], gate["gate"]) == (1, 3, "D22")
        assert not {"crew_id", "availability", "audit", "concerns"} & gate.keys()
    async with private(config, create_edge) as edge:
        assert (await edge.get(OPERATIONS)).status_code == 404
        assert (await edge.get(SEATS)).status_code == 404
        assert (await edge.post(BOOKING, json={"reference": "MIA001"})).status_code == 404


@pytest.mark.anyio
@pytest.mark.parametrize("fault", ["malformed", "inconsistent", "wrong_flight", "timeout", "offline"])
async def test_legacy_failures_do_not_impair_operational_board(setup, fault):
    settings, passwords, _ = setup
    broken = FastAPI()

    @broken.get(LEGACY_SEATS)
    def broken_inventory():
        if fault == "timeout":
            time.sleep(.4)
        if fault == "malformed":
            return JSONResponse("bad inventory")
        return {"flight_id": "wrong" if fault == "wrong_flight" else "demo-245", "cabins": [
            {"cabin": "Economy", "capacity": 10, "reserved": 12 if fault == "inconsistent" else 2},
        ]}

    @broken.post("/api/v1/itineraries/lookup")
    def broken_itinerary():
        return JSONResponse({"reference": "MIA001", "segments": "private internal exception"})

    async def check(port):
        async with private(replace(settings, legacy_port=port, legacy_timeout_seconds=.1)) as client:
            await login(client, passwords)
            assert (await client.get(OPERATIONS)).status_code == 200
            result = await client.get(SEATS)
            assert result.status_code == 503 and "available" not in result.json()
            result = await client.post(BOOKING, json={"reference": "MIA001"})
            assert result.status_code == 503 and "private internal" not in json.dumps(result.json())

    if fault == "offline":
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            await check(listener.getsockname()[1])
    else:
        with server(broken) as port:
            await check(port)


@pytest.mark.anyio
async def test_disposable_three_store_backup_restore_and_delivery(setup, tmp_path):
    from skyconnect.data.crew_demo import seed_crew_demo
    from skyconnect.events.bus import EventBus
    from skyconnect.reporting.export import export
    from skyconnect.reporting.reports import report

    settings, passwords, legacy_path = setup
    seed_crew_demo(settings)
    async with private(settings) as client:
        await login(client, passwords, "ops.demo")
        flight = await client.patch("/api/v1/ops/flights/demo-245/status", json={
            "request_id": str(uuid4()), "expected_version": 1, "status": "delayed",
            "estimated_departure_utc": "2026-12-10T16:30:00Z", "reason": "Fictional restore drill",
        })
        assert flight.status_code == 200
        board_path = "/api/v1/ops/flights/demo-245/crew"
        board = (await client.get(board_path)).json()
        crew = await client.post(board_path + "/assignments", json={
            "request_id": str(uuid4()), "expected_revision": board["revision"],
            "slot_id": "demo-245-captain", "crew_id": "demo-c12", "reason": "Fictional roster",
        })
        assert crew.status_code == 200

    bus = EventBus(settings.operational_db)
    assert bus.publish() == 2
    assert bus.deliver_one()
    original_delivery = {"pending": 1, "completed": 1, "retry": 0, "dead": 0}
    assert bus.status() == original_delivery
    assert export(settings)["accepted"] == 2

    restored = Settings(tmp_path / "restore")
    restored_legacy = tmp_path / "restore-legacy" / "reservations.sqlite3"
    tables = [
        ("flights", "crew_assignments", "flight_status_audit", "crew_scheduling_audit", "event_deliveries"),
        ("historical_events", "daily_metrics"),
        ("bookings",),
    ]
    originals = (settings.operational_db, settings.historical_db, legacy_path)
    destinations = (restored.operational_db, restored.historical_db, restored_legacy)
    backup_root = tmp_path / "offline-backups"
    backup_root.mkdir()
    for source, target, version, checks in zip(originals, destinations, (5, 2, 1), tables, strict=True):
        saved = backup_root / source.name
        target.parent.mkdir(exist_ok=True)
        assert not target.exists()
        with connect(source, read_only=True) as db, connect(saved) as backup:
            db.backup(backup)
        with connect(saved, read_only=True) as backup, connect(target) as db:
            backup.backup(db)
        with connect(source, read_only=True) as before, connect(target, read_only=True) as after:
            assert after.execute("PRAGMA user_version").fetchone()[0] == version
            assert after.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
            assert after.execute("PRAGMA foreign_key_check").fetchall() == []
            for table in checks:
                sql = f"SELECT * FROM {table} ORDER BY rowid"
                assert before.execute(sql).fetchall() == after.execute(sql).fetchall()

    assert report(restored)["status"]["watermark"] == report(settings)["status"]["watermark"] == 2
    restored_bus = EventBus(restored.operational_db)
    assert restored_bus.status() == original_delivery
    assert restored_bus.step() == (0, 1)
    assert restored_bus.status() == {**original_delivery, "pending": 0, "completed": 2}
    with connect(restored.operational_db, read_only=True) as db:
        notices = db.execute("SELECT * FROM notifications ORDER BY id").fetchall()
    assert notices and restored_bus.step() == (0, 0)
    with connect(restored.operational_db, read_only=True) as db:
        assert db.execute("SELECT * FROM notifications ORDER BY id").fetchall() == notices
    assert bus.status() == original_delivery

    restored_passwords = create_demo_credentials(restored.credentials_file)
    create_key(restored.legacy_key_file)
    with server(create_legacy(restored_legacy, restored.legacy_key_file)) as port:
        async with private(replace(restored, legacy_port=port)) as client:
            await login(client, restored_passwords)
            assert (await client.get(SEATS)).json()["available"] == 36
            itinerary = await client.post(BOOKING, json={"reference": "MIAGT1"})
            assert itinerary.status_code == 200 and itinerary.json()["connections"]
