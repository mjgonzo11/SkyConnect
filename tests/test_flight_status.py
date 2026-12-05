import json
from datetime import UTC, datetime, timedelta
from importlib.resources import files
from uuid import uuid4

import httpx
import pytest

from skyconnect.config import Settings
from skyconnect.data.database import connect, initialize
from skyconnect.data.seed import seed
from skyconnect.private_api.auth import create_demo_credentials
from skyconnect.private_api.main import create_app
from skyconnect.simulators.flight_feed import generate_key
from skyconnect.web.public_edge import create_edge

OPS_PATH = "/api/v1/ops/flights/demo-245/status"
FEED_PATH = "/api/v1/integrations/flights/demo-245/status"


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def setup(tmp_path):
    settings = Settings(tmp_path, refresh_seconds=1)
    initialize(settings)
    seed(settings)
    generate_key(settings.feed_key_file)
    return settings, create_demo_credentials(settings.credentials_file)


def client(settings):
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=create_app(settings)), base_url="http://127.0.0.1",
    )


async def login(http, passwords, user="ops.demo"):
    response = await http.post("/api/v1/auth/login", json={"username": user, "password": passwords[user]})
    assert response.status_code == 200


def command(**overrides):
    return {
        "request_id": str(uuid4()), "expected_version": 1, "status": "delayed",
        "estimated_departure_utc": "2026-12-10T10:30:00-05:00", "reason": "Fictional weather hold",
        **overrides,
    }


def state(settings):
    with connect(settings.operational_db, read_only=True) as db:
        flight = tuple(db.execute(
            "SELECT status, version, estimated_departure_utc, confirmed_at_utc FROM flights WHERE id='demo-245'",
        ).fetchone())
        audit = [dict(row) for row in db.execute("SELECT * FROM flight_status_audit ORDER BY id")]
        events = [dict(row) for row in db.execute("SELECT * FROM outbox_events ORDER BY id")]
    return flight, audit, events


@pytest.mark.anyio
async def test_update_restart_replay_and_client_projections(setup):
    settings, passwords = setup
    payload = command()
    async with client(settings) as http:
        await login(http, passwords)
        assert (await http.get("/api/v1/ops/flights")).json()["flights"][0]["version"] == 1
        result = await http.patch(OPS_PATH, json=payload)
        assert result.status_code == 200
        confirmed = result.json()["flight"]
        assert confirmed["estimated_departure_utc"] == "2026-12-10T15:30:00.000000Z"
        assert result.json()["duplicate"] is False
    flight, audit, events = state(settings)
    assert flight == ("delayed", 2, confirmed["estimated_departure_utc"], confirmed["confirmed_at_utc"])
    assert len(audit) == len(events) == 1
    assert (audit[0]["actor"], audit[0]["source"], audit[0]["reason"]) == (
        "ops.demo", "operations", payload["reason"],
    )
    assert json.loads(audit[0]["before_json"])["status"] == "scheduled"
    assert (events[0]["audit_id"], events[0]["event_type"], events[0]["status"]) == (
        audit[0]["id"], "flight.status_changed", "pending",
    )
    assert events[0]["aggregate_version"] == 2
    assert json.loads(events[0]["payload_json"])["status"] == "delayed"

    async with client(settings) as restarted:
        assert (await restarted.get("/api/v1/health/ready")).status_code == 200
        public = (await restarted.get("/api/v1/public/flights")).json()["flights"][0]
        assert public["status"] == "delayed" and public["confirmed_at_utc"] == confirmed["confirmed_at_utc"]
        assert not {"id", "version", "actor", "source", "reason", "status_observed_at_utc"} & public.keys()
        await login(restarted, passwords)
        duplicate = await restarted.patch(OPS_PATH, json=payload)
        assert duplicate.json() == {"flight": confirmed, "duplicate": True}
        assert (await restarted.patch(OPS_PATH, json={**payload, "reason": "Different reason"})).status_code == 409
        assert (await restarted.patch(OPS_PATH, json=command())).status_code == 409
        await login(restarted, passwords, "crew.demo")
        schedule = (await restarted.get("/api/v1/crew/me/schedule")).json()["assignments"]
        assert [(row["flight_number"], row["status"]) for row in schedule] == [("SC245", "delayed")]
        assert schedule[0]["estimated_departure_utc"] == confirmed["estimated_departure_utc"]
        await login(restarted, passwords, "gate.demo")
        gate = (await restarted.get("/api/v1/gate/flights")).json()["flights"][0]
        assert gate == public
    assert state(settings) == (flight, audit, events)


@pytest.mark.anyio
async def test_unauthorized_commands(setup):
    settings, passwords = setup
    async with client(settings) as http:
        assert (await http.patch(OPS_PATH, json=command())).status_code == 401
        for user in ("crew.demo", "gate.demo"):
            await login(http, passwords, user)
            assert (await http.patch(OPS_PATH, json=command())).status_code == 403
        assert (await http.post(FEED_PATH, json=command(observed_at_utc=datetime.now(UTC).isoformat()))).status_code == 401
    assert state(settings)[1:] == ([], [])


@pytest.mark.anyio
@pytest.mark.parametrize(("overrides", "code"), [
    ({"status": "boarding"}, 422),
    ({"estimated_departure_utc": "2026-12-10T15:30:00"}, 422),
    ({"estimated_departure_utc": "2026-02-30T15:30:00Z"}, 422),
    ({"estimated_departure_utc": "2026-12-10T14:30:00Z"}, 422),
    ({"estimated_departure_utc": None}, 422),
    ({"status": "arrived", "estimated_departure_utc": None}, 409),
    ({"status": "departed"}, 422),
    ({"reason": " "}, 422),
    ({"request_id": "bad-uuid"}, 422),
    ({"expected_version": "1"}, 422),
])
async def test_validation_leaves_no_writes(setup, overrides, code):
    settings, passwords = setup
    before = state(settings)
    async with client(settings) as http:
        await login(http, passwords)
        response = await http.patch(OPS_PATH, json=command(**overrides))
    assert response.status_code == code
    assert state(settings) == before


@pytest.mark.anyio
async def test_unknown_flight_and_transition_progression(setup):
    settings, passwords = setup
    async with client(settings) as http:
        await login(http, passwords)
        missing = await http.patch(OPS_PATH.replace("demo-245", "missing"), json=command())
        assert missing.status_code == 404
        for version, status, estimate in (
            (1, "delayed", "2026-12-10T15:30:00Z"),
            (2, "delayed", "2026-12-10T16:00:00Z"),
            (3, "scheduled", None),
            (4, "departed", None),
            (5, "arrived", None),
        ):
            result = await http.patch(OPS_PATH, json=command(
                expected_version=version, status=status, estimated_departure_utc=estimate,
            ))
            assert result.status_code == 200
        terminal = await http.patch(OPS_PATH, json=command(expected_version=6))
        assert terminal.status_code == 409


@pytest.mark.anyio
async def test_injected_outbox_failure_rolls_back_status_and_audit(setup):
    settings, passwords = setup
    with connect(settings.operational_db) as db:
        db.execute("""CREATE TRIGGER fixture_failure BEFORE INSERT ON outbox_events
                      BEGIN SELECT RAISE(ABORT, 'fixture failure'); END""")
    before = state(settings)
    payload = command()
    async with client(settings) as http:
        await login(http, passwords)
        assert (await http.patch(OPS_PATH, json=payload)).status_code == 503
        assert state(settings) == before
        with connect(settings.operational_db) as db:
            db.execute("DROP TRIGGER fixture_failure")
        assert (await http.patch(OPS_PATH, json=payload)).status_code == 200
    assert [len(items) for items in state(settings)[1:]] == [1, 1]


@pytest.mark.anyio
async def test_feed_replay_observation_order_and_conflicting_manual_update(setup):
    settings, passwords = setup
    key = settings.feed_key_file.read_text()
    now = datetime.now(UTC)
    observed = (now - timedelta(seconds=10)).isoformat()
    payload = command(observed_at_utc=observed)
    async with client(settings) as http:
        assert (await http.post(FEED_PATH, headers={"Authorization": "Bearer wrong"}, json=payload)).status_code == 401
        headers = {"Authorization": f"Bearer {key}"}
        assert (await http.post(FEED_PATH, headers=headers, json=payload)).status_code == 200
        assert (await http.post(FEED_PATH, headers=headers, json=payload)).json()["duplicate"] is True
        stale = command(expected_version=2, observed_at_utc=observed, status="cancelled", estimated_departure_utc=None)
        assert (await http.post(FEED_PATH, headers=headers, json=stale)).status_code == 409
        future = {**stale, "observed_at_utc": (now + timedelta(days=1)).isoformat()}
        assert (await http.post(FEED_PATH, headers=headers, json=future)).status_code == 422
        await login(http, passwords)
        assert (await http.patch(OPS_PATH, json=command())).status_code == 409
        manual = command(expected_version=2, status="scheduled", estimated_departure_utc=None)
        assert (await http.patch(OPS_PATH, json=manual)).status_code == 200
        assert (await http.post(FEED_PATH, headers=headers, json=payload)).json()["flight"]["version"] == 2
        assert state(settings)[0][:2] == ("scheduled", 3)
    assert [row["source"] for row in state(settings)[1]] == ["simulated_feed", "operations"]


def test_upgrade_v1_preserves_existing_data(tmp_path):
    settings = Settings(tmp_path)
    for path, filename in (
        (settings.operational_db, "operational.sql"),
        (settings.historical_db, "historical.sql"),
    ):
        ddl = files("skyconnect.data").joinpath("sql", filename).read_text(encoding="utf-8")
        with connect(path) as db:
            db.executescript(ddl + "\nPRAGMA user_version=1;")
    seed(settings)
    with connect(settings.operational_db) as db:
        db.execute("UPDATE flights SET status='delayed', version=4 WHERE id='demo-245'")
    with connect(settings.historical_db) as db:
        db.execute("INSERT INTO daily_metrics VALUES ('MIA', '2026-12-10', 'delays', 1)")
    initialize(settings, operational_version=3, historical_version=1)
    initialize(settings, operational_version=3, historical_version=1)
    assert state(settings) == (("delayed", 4, None, None), [], [])
    with connect(settings.operational_db) as db:
        assert db.execute("PRAGMA user_version").fetchone()[0] == 3
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
        assert db.execute("SELECT count(*) FROM crew_assignments").fetchone()[0] == 1
        assert db.execute("SELECT count(*) FROM gate_assignments").fetchone()[0] == 2
    with connect(settings.historical_db) as db:
        assert db.execute("PRAGMA user_version").fetchone()[0] == 1
        assert db.execute("SELECT metric_value FROM daily_metrics").fetchone()[0] == 1


@pytest.mark.anyio
async def test_polling_configuration_exposed_without_exposing_commands(setup):
    settings, _ = setup
    async with client(settings) as http:
        assert 'data-refresh-seconds="1"' in (await http.get("/crew")).text
        assert 'data-refresh-seconds="1"' in (await http.get("/gate")).text
    edge = httpx.ASGITransport(app=create_edge(settings))
    async with httpx.AsyncClient(transport=edge, base_url="http://127.0.0.1") as http:
        assert 'data-refresh-seconds="1"' in (await http.get("/")).text
        assert (await http.patch(OPS_PATH, json=command())).status_code == 404
        assert (await http.post(FEED_PATH, json=command())).status_code == 404
