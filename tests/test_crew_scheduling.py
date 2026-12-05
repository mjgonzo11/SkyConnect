import asyncio
from datetime import UTC, datetime, timedelta
from importlib.resources import files
from uuid import uuid4

import httpx
import pytest

from skyconnect.config import Settings
from skyconnect.data.crew_demo import seed_crew_demo
from skyconnect.data.crew_rules import merged, overlaps, policy_problems, workload
from skyconnect.data.database import connect, initialize
from skyconnect.data.flight_status import update_flight
from skyconnect.data.seed import seed
from skyconnect.private_api.auth import create_demo_credentials
from skyconnect.private_api.main import create_app
from skyconnect.web.public_edge import create_edge

CREW = "/api/v1/crew/me/schedule"
SC245 = "/api/v1/ops/flights/demo-245/crew"
SC371 = "/api/v1/ops/flights/demo-371/crew"
REPORT = "/api/v1/crew/me/flights/demo-245/issues"


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def setup(tmp_path):
    settings = Settings(tmp_path)
    initialize(settings)
    seed(settings)
    seed_crew_demo(settings)
    return settings, create_demo_credentials(settings.credentials_file)


def client(settings, app_factory=create_app):
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app_factory(settings)), base_url="http://127.0.0.1",
    )


async def login(http, passwords, username="ops.demo"):
    response = await http.post("/api/v1/auth/login", json={"username": username, "password": passwords[username]})
    assert response.status_code == 200


def command(revision=1, **fields):
    return {"request_id": str(uuid4()), "expected_revision": revision, **fields}


def rows(slot):
    return {person["id"]: person for person in slot["candidates"]}


def counts(settings):
    with connect(settings.operational_db, read_only=True) as db:
        return tuple(db.execute(f"SELECT count(*) FROM {table}").fetchone()[0] for table in (
            "crew_assignments", "crew_scheduling_audit", "crew_outbox_events", "crew_scheduling_issues",
        ))


@pytest.mark.anyio
async def test_auto_fills_slots_deterministically_and_explains_shortage(setup):
    settings, passwords = setup
    async with client(settings) as http:
        await login(http, passwords)
        before = (await http.get(SC371)).json()
        officer = rows(before["slots"][1])
        assert "qualification" in officer["demo-c21"]["codes"]
        assert "availability" in officer["demo-c22"]["codes"]
        assert "excessive_duty" in officer["demo-c23"]["codes"]
        captains = rows(before["slots"][0])
        assert "overlap" in captains["demo-c01"]["codes"]
        assert captains["demo-c11"]["eligible"] and captains["demo-c12"]["eligible"]
        payload = command()
        result = await http.post(SC371 + "/schedule", json=payload)
        assert result.status_code == 200
        board = result.json()["board"]
        assert board["staffing"] == "partially staffed"
        assert [slot["crew_id"] for slot in board["slots"]] == ["demo-c11", "demo-c02", "demo-c03", None]
        assert board["issues"][0]["kind"] == "no_eligible_crew"
        assert "qualification" in board["issues"][0]["detail"]
        assert counts(settings) == (4, 4, 4, 1)
        replay = await http.post(SC371 + "/schedule", json=payload)
        assert replay.json()["duplicate"] is True
        assert (await http.post(SC371 + "/schedule", json={**payload, "expected_revision": 2})).status_code == 409
        assert (await http.post(SC371 + "/schedule", json=command())).status_code == 409
        repeat = await http.post(SC371 + "/schedule", json=command(2))
        assert repeat.json()["board"]["revision"] == 2
        assert counts(settings) == (4, 4, 4, 1)


@pytest.mark.anyio
async def test_workload_prioritization_and_multiple_slots_prevent_overlap(setup):
    settings, passwords = setup
    with connect(settings.operational_db) as db:
        db.execute("""INSERT INTO crew_duty_blocks VALUES
                      ('prior', 'demo-c11', '2026-12-08T08:00:00Z', '2026-12-08T10:00:00Z')""")
        db.execute("""
            INSERT INTO crew_slots (id, flight_id, crew_role, slot_number)
            VALUES ('extra-captain', 'demo-371', 'captain', 2)
        """)
    async with client(settings) as http:
        await login(http, passwords)
        result = await http.post(SC371 + "/schedule", json=command())
        assert result.status_code == 200
        assert [slot["crew_id"] for slot in result.json()["board"]["slots"][:2]] == ["demo-c12", "demo-c11"]
        assert "overlap" in next(
            row["codes"] for row in result.json()["rejections"]["extra-captain"] if row["id"] == "demo-c12"
        )


@pytest.mark.anyio
async def test_rest_warning_persists_without_removing_confirmed_assignment(setup):
    settings, passwords = setup
    async with client(settings) as http:
        await login(http, passwords, "crew.demo")
        own = (await http.get(CREW)).json()
        assert len(own["availability"]) == len(own["warnings"]) == 1
        assert "Rest between" in own["warnings"][0]["detail"]
        await login(http, passwords)
        result = await http.post(SC245 + "/schedule", json=command())
        board = result.json()["board"]
        assert board["staffing"] == "fully staffed"
        assert board["slots"][0]["crew_id"] == "demo-c01"
        assert board["issues"][0]["kind"] == "insufficient_rest"
    with connect(settings.operational_db, read_only=True) as db:
        assert db.execute("SELECT count(*) FROM crew_outbox_events WHERE event_type='crew.rest_violation_detected'").fetchone()[0] == 1


@pytest.mark.anyio
async def test_manual_reassignment_rejects_bad_candidate_then_confirms_and_survives_restart(setup):
    settings, passwords = setup
    async with client(settings) as http:
        await login(http, passwords)
        bad = command(slot_id="demo-245-captain", crew_id="demo-c21", reason="Test wrong role")
        result = await http.post(SC245 + "/assignments", json=bad)
        assert result.status_code == 409
        assert (await http.post(SC245 + "/assignments", json=bad)).json()["duplicate"] is True
        assert (await http.get(SC245)).json()["slots"][0]["crew_id"] == "demo-c01"
        assert counts(settings) == (1, 0, 0, 0)
        good = command(slot_id="demo-245-captain", crew_id="demo-c12", reason="Fictional roster adjustment")
        result = await http.post(SC245 + "/assignments", json=good)
        assert result.status_code == 200
        assert result.json()["board"]["slots"][0]["crew_id"] == "demo-c12"
        rest = command(2, slot_id="demo-245-captain", crew_id="demo-c01", reason="Try original captain")
        refused = await http.post(SC245 + "/assignments", json=rest)
        assert refused.status_code == 409 and "Rest between" in refused.json()["detail"]
    async with client(settings) as restarted:
        await login(restarted, passwords)
        assert (await restarted.post(SC245 + "/assignments", json=good)).json()["duplicate"] is True
        await login(restarted, passwords, "crew.demo")
        assert (await restarted.get(CREW)).json()["assignments"] == []
    with connect(settings.operational_db, read_only=True) as db:
        row = db.execute("SELECT before_json, after_json FROM crew_scheduling_audit").fetchone()
        assert "demo-c01" in row["before_json"] and "demo-c12" in row["after_json"]
        assert db.execute("SELECT status FROM crew_outbox_events").fetchone()[0] == "pending"
        assert db.execute("SELECT count(*) FROM crew_assignments WHERE active=1").fetchone()[0] == 1


@pytest.mark.anyio
async def test_crew_concern_identity_lifecycle_and_replay(setup):
    settings, passwords = setup
    async with client(settings) as http:
        await login(http, passwords, "crew.demo")
        payload = {"request_id": str(uuid4()), "slot_id": "demo-245-captain", "reason": "Conflicting report time"}
        forbidden = await http.post(REPORT, json={**payload, "slot_id": "demo-245-first_officer"})
        assert forbidden.status_code == 404
        assert (await http.post(REPORT, json={**payload, "crew_id": "demo-c11"})).status_code == 422
        assert (await http.post(REPORT, json=payload)).status_code == 200
        assert (await http.post(REPORT, json=payload)).json()["duplicate"] is True
        issue = (await http.get(CREW)).json()["issues"][0]
        await login(http, passwords)
        for revision, state in ((2, "acknowledged"), (3, "resolved")):
            result = await http.post(SC245 + "/issues/review", json=command(
                revision, issue_id=issue["id"], state=state, reason="Reviewed with fictional crew",
            ))
            assert result.status_code == 200 and result.json()["board"]["issues"][0]["state"] == state
        assert (await http.post(SC245 + "/issues/review", json=command(
            4, issue_id=issue["id"], state="acknowledged", reason="Invalid reversal",
        ))).status_code == 409
        await login(http, passwords, "crew.demo")
        assert (await http.get(CREW)).json()["issues"][0]["state"] == "resolved"
    assert counts(settings) == (1, 3, 3, 1)


@pytest.mark.anyio
async def test_concurrent_commands_cannot_reuse_slot_or_overlap_across_flights(setup):
    settings, passwords = setup
    async with client(settings) as http:
        await login(http, passwords)
        payloads = [
            command(slot_id=slot_id, crew_id="demo-c11", reason="Concurrency fixture")
            for slot_id in ("demo-245-captain", "demo-245-captain", "demo-371-captain")
        ]
        responses = await asyncio.gather(*(
            http.post(path + "/assignments", json=payload)
            for path, payload in zip((SC245, SC245, SC371), payloads)
        ))
        assert sorted(response.status_code for response in responses) == [200, 409, 409]
    with connect(settings.operational_db, read_only=True) as db:
        assert db.execute("SELECT count(*) FROM crew_assignments WHERE crew_id='demo-c11' AND active=1").fetchone()[0] == 1
    assert counts(settings)[1:3] == (1, 1)


@pytest.mark.anyio
async def test_atomic_rollback_and_repeatable_retry(setup):
    settings, passwords = setup
    with connect(settings.operational_db) as db:
        db.execute("""CREATE TRIGGER fail_middle BEFORE INSERT ON crew_outbox_events
                      WHEN (SELECT count(*) FROM crew_outbox_events) = 1
                      BEGIN SELECT RAISE(ABORT, 'fixture failure'); END""")
    async with client(settings) as http:
        await login(http, passwords)
        payload = command()
        assert (await http.post(SC371 + "/schedule", json=payload)).status_code == 503
        assert (await http.get(SC371)).json()["revision"] == 1
        assert counts(settings) == (1, 0, 0, 0)
        with connect(settings.operational_db) as db:
            db.execute("DROP TRIGGER fail_middle")
        assert (await http.post(SC371 + "/schedule", json=payload)).status_code == 200


@pytest.mark.anyio
@pytest.mark.parametrize("status", ["cancelled", "departed", "arrived"])
async def test_flight_status_change_invalidates_board_and_blocks_scheduling(setup, status):
    settings, passwords = setup
    with connect(settings.operational_db) as db:
        db.execute("UPDATE flights SET status=?, version=version+1 WHERE id='demo-245'", (status,))
    async with client(settings) as http:
        await login(http, passwords)
        assert (await http.get(SC245)).json()["revision"] == 2
        assert "stale" in (await http.post(SC245 + "/schedule", json=command())).json()["detail"]
        assert (await http.post(SC245 + "/schedule", json=command(2))).status_code == 409
    assert counts(settings) == (1, 0, 0, 0)


@pytest.mark.anyio
async def test_role_denial_public_isolation_and_inactive_candidate(setup):
    settings, passwords = setup
    with connect(settings.operational_db) as db:
        db.execute("UPDATE crew_members SET active=0 WHERE id='demo-c11'")
    async with client(settings) as http:
        assert (await http.get(SC371)).status_code == 401
        for name in ("crew.demo", "gate.demo"):
            await login(http, passwords, name)
            assert (await http.post(SC371 + "/schedule", json=command())).status_code == 403
        for path in ("/api/v1/public/flights", "/api/v1/gate/flights"):
            result = await http.get(path)
            assert result.status_code == 200
            assert not {"availability", "qualifications", "crew_id", "slots"} & result.json()["flights"][0].keys()
        await login(http, passwords)
        board = (await http.get(SC371)).json()
        assert rows(board["slots"][0])["demo-c11"]["codes"] == ["inactive"]
    async with client(settings, create_edge) as edge:
        assert (await edge.post(SC371 + "/schedule", json=command())).status_code == 404


def test_interval_boundaries_and_unique_workload():
    def time(hour):
        return datetime(2026, 12, 10, hour, tzinfo=UTC)
    proposal = (time(10), time(12))
    adjacent = (time(0), time(10))
    rest, duty = timedelta(hours=10), timedelta(hours=12)
    assert not overlaps(adjacent, proposal)
    assert policy_problems(proposal, [adjacent], rest, duty) == []
    assert policy_problems((time(10), time(13)), [adjacent], rest, duty) == ["excessive_duty"]
    assert policy_problems(proposal, [(time(22), time(23))], rest, duty) == []
    assert policy_problems(proposal, [(time(21), time(22))], rest, duty) == ["insufficient_rest"]
    assert merged([adjacent, (time(5), time(7))]) == [adjacent]
    assert workload([adjacent, (time(5), time(7))], time(10)) == 10 * 3600


def test_v2_migration_preserves_flight_events_and_historical_store(tmp_path):
    settings = Settings(tmp_path)
    sql = files("skyconnect.data").joinpath("sql")
    for path, schemas in (
        (settings.operational_db, ("operational.sql", "operational_v2.sql")),
        (settings.historical_db, ("historical.sql",)),
    ):
        with connect(path) as db:
            for schema in schemas:
                db.executescript(sql.joinpath(schema).read_text())
            db.execute(f"PRAGMA user_version={len(schemas)}")
    seed(settings)
    update_flight(settings.operational_db, "demo-245", {
        "request_id": str(uuid4()), "expected_version": 1, "status": "delayed",
        "estimated_departure_utc": "2026-12-10T15:30:00Z", "reason": "Fixture",
    }, "operations", "ops.demo")
    with connect(settings.historical_db) as db:
        db.execute("INSERT INTO daily_metrics VALUES ('MIA', '2026-12-10', 'delays', 1)")
    initialize(settings, operational_version=3, historical_version=1)
    initialize(settings, operational_version=3, historical_version=1)
    seed_crew_demo(settings)
    seed_crew_demo(settings)
    with connect(settings.operational_db, read_only=True) as db:
        assert db.execute("PRAGMA user_version").fetchone()[0] == 3
        assert tuple(db.execute("SELECT status, version, scheduling_revision FROM flights WHERE id='demo-245'").fetchone()) == ("delayed", 2, 1)
        assert db.execute("SELECT count(*) FROM flight_status_audit").fetchone()[0] == 1
        assert db.execute("SELECT status FROM outbox_events").fetchone()[0] == "pending"
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
    with connect(settings.historical_db, read_only=True) as db:
        assert db.execute("PRAGMA user_version").fetchone()[0] == 1
        assert db.execute("SELECT metric_value FROM daily_metrics").fetchone()[0] == 1


@pytest.mark.anyio
async def test_reviewed_offline_draft_uses_revision_and_exact_receipt(setup, monkeypatch):
    from types import SimpleNamespace

    from skyconnect.desktop.crew import CrewWindow

    settings, passwords = setup
    async with client(settings) as http:
        await login(http, passwords)
        board = (await http.get(SC245)).json()
        window = CrewWindow.__new__(CrewWindow)
        window.window = None
        window.owner = SimpleNamespace(pending=False)
        window.board = board
        window.stale = True
        window.draft = None
        window.feedback = SimpleNamespace(set=lambda _text: None)
        window.draft_status = window.feedback
        window.selected_slot = lambda: window.board["slots"][0]
        window.candidates = SimpleNamespace(selection=lambda: ("demo-c12",))
        monkeypatch.setattr("skyconnect.desktop.crew.simpledialog.askstring", lambda *a, **kw: "Offline roster review")
        prompts, sends = [], []
        monkeypatch.setattr("skyconnect.desktop.crew.messagebox.askyesno",
                            lambda _title, text, **kw: prompts.append(text) or True)
        window.run = lambda path, body, *_args, **_kwargs: sends.append((path, body))

        before = counts(settings)
        window.save_draft()
        assert window.draft.revision == board["revision"]
        window.submit_draft()
        assert not sends and not prompts and counts(settings) == before
        window.discard_draft()
        assert window.draft is None
        window.save_draft()

        original = command(board["revision"], slot_id="demo-245-captain", crew_id="demo-c12",
                           reason="Stale attempt")
        change = await http.post(SC245 + "/assignments", json=command(
            board["revision"], slot_id="demo-245-captain", crew_id="demo-c11", reason="Confirmed elsewhere",
        ))
        assert change.status_code == 200
        with_change = counts(settings)
        assert (await http.post(SC245 + "/assignments", json=original)).status_code == 409
        assert counts(settings) == with_change

        window.board = (await http.get(SC245)).json()
        window.stale = False
        assert not sends
        window.submit_draft()
        assert "Reconcile" in prompts[-1]
        assert window.board["slots"][0]["display_name"] in prompts[-1]
        path, approved = sends[-1]
        assert approved["expected_revision"] == window.board["revision"]
        assert window.draft.revision == board["revision"]
        result = await http.post(SC245 + path, json=approved)
        assert result.status_code == 200 and result.json()["board"]["slots"][0]["crew_id"] == "demo-c12"
        window.board = (await http.get(SC245)).json()
        window.submit_draft()
        assert "Retry the original request unchanged" in prompts[-1] and sends[-1][1] == approved
        assert (await http.post(SC245 + path, json=approved)).json()["duplicate"] is True
        after = counts(settings)
        assert after[1:3] == tuple(value + 1 for value in with_change[1:3])


@pytest.mark.anyio
async def test_delayed_duty_warns_all_confirmed_slots_without_changing_them(setup, monkeypatch):
    from skyconnect.private_api.auth import DEMO_USERS

    settings, passwords = setup
    expected_crew = ["demo-c12", "demo-c02", "demo-c03"]
    async with client(settings) as ops, client(settings) as crew:
        await login(ops, passwords)
        scheduled = (await ops.post(SC245 + "/schedule", json=command())).json()["board"]
        captain = scheduled["slots"][0]
        assert captain["warnings"] and not captain["revised_conflicts"]
        assigned = await ops.post(SC245 + "/assignments", json=command(
            scheduled["revision"], slot_id=captain["id"], crew_id="demo-c12", reason="Resolve rest conflict",
        ))
        assert assigned.status_code == 200
        before = assigned.json()["board"]
        assert before["filled"] == 3
        assert [slot["crew_id"] for slot in before["slots"]] == expected_crew
        assert all(not slot["warnings"] and not slot["revised_conflicts"] for slot in before["slots"])

        def delay(version, estimate):
            return ops.patch("/api/v1/ops/flights/demo-245/status", json={
                "request_id": str(uuid4()), "expected_version": version, "status": "delayed",
                "estimated_departure_utc": estimate, "reason": "Fictional duty acceptance",
            })

        baseline = counts(settings)
        assert (await delay(1, "2026-12-10T19:30:00Z")).status_code == 200
        revised = (await ops.get(SC245)).json()
        assert revised["revision"] == before["revision"] + 1
        assert revised["duty"] == ["2026-12-10T18:30:00.000000Z", "2026-12-10T21:45:00.000000Z"]
        assert revised["duty"] != before["duty"]
        assert revised["filled"] == 3 and revised["staffing"] == "fully staffed"
        availability_warning = "Availability does not cover the entire duty interval."
        for old, new in zip(before["slots"], revised["slots"], strict=True):
            for field in ("assignment_id", "crew_id", "starts_at_utc", "ends_at_utc"):
                assert old[field] == new[field]
            assert new["warnings"] == []
            assert new["revised_conflicts"] == [availability_warning]
            assert not rows(new)[new["crew_id"]]["eligible"]

        await login(crew, passwords, "crew.demo")
        assert (await crew.get(CREW)).json()["revised_warnings"] == []
        for slot in revised["slots"]:
            monkeypatch.setitem(DEMO_USERS, "crew.demo", ("crew", slot["crew_id"]))
            await login(crew, passwords, "crew.demo")
            own = (await crew.get(CREW)).json()
            assert own["revised_warnings"] == [{
                "slot_id": slot["id"], "duty": revised["duty"], "reasons": [availability_warning],
            }]
            assert "candidates" not in own["revised_warnings"][0]
            assert (await crew.get(SC245)).status_code == 403
        assert "revised_conflicts" not in (await ops.get("/api/v1/public/flights")).text
        assert "revised_warnings" not in (await ops.get("/api/v1/public/flights")).text
        assert counts(settings) == baseline

        for revision, detail in ((before["revision"], "stale"), (revised["revision"], "Availability")):
            refused = await ops.post(SC245 + "/assignments", json=command(
                revision, slot_id=captain["id"], crew_id="demo-c11", reason="Unsafe change",
            ))
            assert refused.status_code == 409 and detail in refused.json()["detail"]
        assert counts(settings) == baseline

        assert (await delay(2, "2026-12-10T18:30:00Z")).status_code == 200
        cleared = (await ops.get(SC245)).json()
        assert cleared["filled"] == 3
        assert all(not slot["revised_conflicts"] for slot in cleared["slots"])
        assert (await crew.get(CREW)).json()["revised_warnings"] == []
        assert counts(settings) == baseline


@pytest.mark.anyio
async def test_revised_duty_reuses_rest_check_without_replacing_confirmed_warning(setup):
    settings, passwords = setup
    with connect(settings.operational_db) as db:
        db.execute(
            "INSERT INTO crew_duty_blocks VALUES (?, ?, ?, ?)",
            ("future-linden", "demo-c02", "2026-12-11T03:00:00Z", "2026-12-11T05:00:00Z"),
        )
    async with client(settings) as ops:
        await login(ops, passwords)
        before = (await ops.post(SC245 + "/schedule", json=command())).json()["board"]
        captain, officer, _ = before["slots"]
        assert captain["warnings"] and not captain["revised_conflicts"]
        assert officer["crew_id"] == "demo-c02" and not officer["warnings"]
        assert not officer["revised_conflicts"]
        result = await ops.patch("/api/v1/ops/flights/demo-245/status", json={
            "request_id": str(uuid4()), "expected_version": 1, "status": "delayed",
            "estimated_departure_utc": "2026-12-10T16:30:00Z", "reason": "Fictional rest case",
        })
        assert result.status_code == 200
        revised = (await ops.get(SC245)).json()
        assert revised["slots"][0]["warnings"] == captain["warnings"]
        shifted_officer = revised["slots"][1]
        assert shifted_officer["warnings"] == []
        assert shifted_officer["revised_conflicts"] == [
            "Rest between separate duty periods is below the prototype minimum.",
        ]
        assert rows(shifted_officer)["demo-c02"]["codes"] == ["insufficient_rest"]
