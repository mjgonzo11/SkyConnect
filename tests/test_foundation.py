import sqlite3

import httpx
import pytest

from skyconnect.config import Settings
from skyconnect.data.database import connect, initialize, transaction
from skyconnect.data.seed import seed
from skyconnect.private_api.main import create_app


@pytest.fixture
def settings(tmp_path):
    return Settings(tmp_path)


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_health_before_and_after_initialization(settings):
    transport = httpx.ASGITransport(app=create_app(settings))
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        live = await client.get("/api/v1/health/live")
        assert live.status_code == 200
        assert live.json() == {"status": "ok"}
        missing = await client.get("/api/v1/health/ready")
        assert missing.status_code == 503
        assert missing.json() == {"detail": "Database unavailable"}
        assert not settings.operational_db.exists()
        initialize(settings)
        ready = await client.get("/api/v1/health/ready")
        assert ready.status_code == 200
        assert ready.json() == {"status": "ready"}
        with connect(settings.historical_db) as connection:
            connection.execute("PRAGMA user_version = 999")
        incompatible = await client.get("/api/v1/health/ready")
        assert incompatible.status_code == 503


def test_separate_databases_and_repeatable_seed(settings):
    initialize(settings)
    seed(settings)
    with connect(settings.operational_db) as connection:
        connection.execute("UPDATE flights SET status = 'delayed' WHERE id = 'demo-245'")
    initialize(settings)
    seed(settings)
    with connect(settings.operational_db, read_only=True) as operational:
        assert [tuple(row) for row in operational.execute(
            "SELECT id, status FROM flights ORDER BY id"
        )] == [("demo-245", "delayed"), ("demo-371", "scheduled")]
        assert operational.execute("SELECT count(*) FROM crew_slots").fetchone()[0] == 6
        assert operational.execute("PRAGMA foreign_key_check").fetchall() == []
        assert operational.execute(
            "SELECT name FROM sqlite_master WHERE name = 'historical_events'"
        ).fetchone() is None
    with connect(settings.historical_db, read_only=True) as historical:
        assert historical.execute("SELECT count(*) FROM historical_events").fetchone()[0] == 0
        assert historical.execute(
            "SELECT name FROM sqlite_master WHERE name = 'flights'"
        ).fetchone() is None


@pytest.mark.parametrize(
    ("statement", "constraint"),
    [
        ("INSERT INTO gates VALUES ('new', 'XXX', 'D1')", "FOREIGN KEY"),
        ("INSERT INTO gates VALUES ('new', 'MIA', 'D22')", "UNIQUE"),
        ("UPDATE flights SET status = 'unknown' WHERE id = 'demo-245'", "CHECK"),
        (
            "INSERT INTO gate_assignments VALUES "
            "('second', 'demo-245', 'mia-d24', '2026-12-10T13:00:00Z', "
            "'2026-12-10T14:00:00Z', 1, 1)",
            "UNIQUE",
        ),
        (
            "INSERT INTO crew_assignments VALUES "
            "('second', 'demo-245-captain', 'demo-c02', '2026-12-10T13:00:00Z', "
            "'2026-12-10T14:00:00Z', 1)",
            "UNIQUE",
        ),
    ],
)
def test_constraints(settings, statement, constraint):
    initialize(settings)
    seed(settings)
    with connect(settings.operational_db) as connection:
        with pytest.raises(sqlite3.IntegrityError, match=constraint):
            connection.execute(statement)


def test_transaction_rolls_back_earlier_write(settings):
    initialize(settings)
    seed(settings)
    with connect(settings.operational_db) as connection:
        with pytest.raises(sqlite3.IntegrityError):
            with transaction(connection):
                connection.execute("UPDATE flights SET status = 'delayed' WHERE id = 'demo-245'")
                connection.execute("INSERT INTO gates VALUES ('new', 'XXX', 'D1')")
    with connect(settings.operational_db, read_only=True) as connection:
        assert connection.execute(
            "SELECT status FROM flights WHERE id = 'demo-245'"
        ).fetchone()[0] == "scheduled"


def test_configuration_uses_override(tmp_path, monkeypatch):
    monkeypatch.setenv("SKYCONNECT_DATA_DIR", str(tmp_path))
    assert Settings.from_environment().operational_db == tmp_path / "operational.sqlite3"


def test_historical_constraints(settings):
    initialize(settings, historical_version=1)
    with connect(settings.historical_db) as connection:
        with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
            connection.execute("INSERT INTO daily_metrics VALUES ('MIA', '2026-12-10', 'delays', -1)")
