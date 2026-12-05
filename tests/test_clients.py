import json
from http.cookies import SimpleCookie

import httpx
import pytest

from skyconnect.config import Settings
from skyconnect.data.database import connect, initialize
from skyconnect.data.seed import seed
from skyconnect.desktop.api import ApiError, OperationsApi
from skyconnect.desktop.model import summary, visible_flights
from skyconnect.private_api import auth
from skyconnect.private_api.main import create_app
from skyconnect.web.public_edge import create_edge


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def setup(tmp_path):
    settings = Settings(tmp_path)
    initialize(settings)
    seed(settings)
    passwords = auth.create_demo_credentials(settings.credentials_file)
    return settings, passwords


@pytest.fixture
async def private_client(setup):
    transport = httpx.ASGITransport(app=create_app(setup[0]))
    async with httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1") as client:
        yield client


ROLE_ROUTES = {
    "crew.demo": "/api/v1/crew/me/schedule",
    "gate.demo": "/api/v1/gate/flights",
    "ops.demo": "/api/v1/ops/flights",
}


@pytest.mark.anyio
@pytest.mark.parametrize("username", ROLE_ROUTES)
async def test_role_access_and_logout(private_client, setup, username):
    path = ROLE_ROUTES[username]
    assert (await private_client.get(path)).status_code == 401
    login = await private_client.post(
        "/api/v1/auth/login", json={"username": username, "password": setup[1][username]},
    )
    assert login.status_code == 200
    cookie = SimpleCookie(login.headers["set-cookie"])[auth.COOKIE]
    assert cookie["httponly"] and cookie["samesite"] == "strict"
    assert (await private_client.get("/api/v1/auth/me")).json()["username"] == username
    for other_path in ROLE_ROUTES.values():
        response = await private_client.get(other_path)
        assert response.status_code == (200 if other_path == path else 403)
        if other_path == path:
            data = response.json()
            assert response.headers["cache-control"] == "no-store"
            assert data["hub"] == "MIA"
            rows = data["assignments"] if username == "crew.demo" else data["flights"]
            assert [row["flight_number"] for row in rows] == (
                ["SC245"] if username == "crew.demo" else ["SC245", "SC371"]
            )
    assert (await private_client.post("/api/v1/auth/logout")).status_code == 204
    private_client.cookies.set(auth.COOKIE, cookie.value, path="/api/v1")
    assert (await private_client.get(path)).status_code == 401


@pytest.mark.anyio
async def test_crew_identity_cannot_be_replaced_by_request(private_client, setup):
    settings, passwords = setup
    with connect(settings.operational_db) as connection:
        connection.execute(
            """INSERT INTO crew_assignments (id, slot_id, crew_id, starts_at_utc, ends_at_utc)
            VALUES ('demo-other', 'demo-371-first_officer', 'demo-c02',
                    '2026-12-10T14:00:00Z', '2026-12-10T18:00:00Z')"""
        )
    await private_client.post(
        "/api/v1/auth/login", json={"username": "crew.demo", "password": passwords["crew.demo"]},
    )
    result = await private_client.get("/api/v1/crew/me/schedule?crew_id=demo-c02")
    assert [row["flight_number"] for row in result.json()["assignments"]] == ["SC245"]


@pytest.mark.anyio
async def test_invalid_login_and_disabled_credentials(private_client, setup):
    for username in ("crew.demo", "unknown"):
        response = await private_client.post(
            "/api/v1/auth/login", json={"username": username, "password": "wrong-demo-password"},
        )
        assert response.status_code == 401
        assert auth.COOKIE not in response.cookies
    too_long = "example-input" * 20
    invalid = await private_client.post(
        "/api/v1/auth/login", json={"username": "crew.demo", "password": too_long},
    )
    assert invalid.status_code == 422
    assert too_long not in invalid.text
    setup[0].credentials_file.unlink()
    response = await private_client.post(
        "/api/v1/auth/login", json={"username": "crew.demo", "password": "anything"},
    )
    assert response.status_code == 503


@pytest.mark.anyio
async def test_staff_pages_and_public_projection(private_client):
    assert 'data-role="crew"' in (await private_client.get("/crew")).text
    assert 'data-role="gate"' in (await private_client.get("/gate")).text
    assert (await private_client.get("/assets/workspace.js")).status_code == 200
    public = await private_client.get("/api/v1/public/flights")
    assert public.status_code == 200
    assert set(public.json()["flights"][0]) == {
        "flight_number", "origin_code", "destination_code", "scheduled_departure_utc",
        "estimated_departure_utc", "gate", "status", "confirmed_at_utc",
    }
    assert public.json()["flights"][0]["gate"] == "D22"


@pytest.mark.anyio
async def test_database_unavailable(tmp_path):
    transport = httpx.ASGITransport(app=create_app(Settings(tmp_path)))
    async with httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1") as client:
        assert (await client.get("/api/v1/public/flights")).status_code == 503


@pytest.mark.anyio
async def test_edge_allowlist_and_unavailable_service(tmp_path, monkeypatch):
    def unavailable(*args, **kwargs):
        raise ConnectionRefusedError

    monkeypatch.setattr("http.client.HTTPConnection.request", unavailable)
    transport = httpx.ASGITransport(app=create_edge(Settings(tmp_path)))
    async with httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1") as client:
        assert 'data-role="passenger"' in (await client.get("/")).text
        assert (await client.get("/api/v1/public/flights")).status_code == 503
        assert (await client.get("/api/v1/ops/flights")).status_code == 404
        assert (await client.post("/api/v1/auth/login")).status_code == 404


def test_desktop_filters_sorts_and_summarizes():
    flights = [
        {"flight_number": "SC371", "origin_code": "MIA", "destination_code": "SJU",
         "gate": "D24", "status": "delayed"},
        {"flight_number": "SC245", "origin_code": "MIA", "destination_code": "ATL",
         "gate": "D22", "status": "scheduled"},
    ]
    assert visible_flights(flights, "d24", "delayed", "flight_number", False) == flights[:1]
    assert visible_flights(flights, "atl", "delayed", "flight_number", False) == []
    assert visible_flights(flights, "", "All statuses", "flight_number", False) == flights[::-1]
    assert visible_flights(flights, "", "All statuses", "flight_number", True) == flights
    assert summary(flights[:1], 2) == "1 of 2 flights  |  1 delayed  |  0 cancelled"


def test_desktop_connection_error(monkeypatch):
    api = OperationsApi("http://127.0.0.1:8000")

    def timeout(*args, **kwargs):
        raise TimeoutError

    monkeypatch.setattr(api.opener, "open", timeout)
    with pytest.raises(ApiError, match="unavailable"):
        api.flights()


def test_demo_passwords_only_stored_as_hashes(setup):
    settings, passwords = setup
    contents = settings.credentials_file.read_text(encoding="utf-8")
    assert set(json.loads(contents)) == set(ROLE_ROUTES)
    assert all(password not in contents for password in passwords.values())
    with pytest.raises(FileExistsError):
        auth.create_demo_credentials(settings.credentials_file)


def test_expired_session_rejected(setup, monkeypatch):
    sessions = auth.Sessions(setup[0].credentials_file)
    token = sessions.start(auth.Identity("crew.demo", "crew", "demo-c01"))
    _, expiry = sessions.sessions[token]
    monkeypatch.setattr(auth.time, "monotonic", lambda: expiry)
    request = auth.Request({"type": "http", "headers": [(b"cookie", f"{auth.COOKIE}={token}".encode())]})
    with pytest.raises(auth.HTTPException) as caught:
        sessions.require(request, "crew")
    assert caught.value.status_code == 401


@pytest.mark.anyio
async def test_browser_origin_cache_and_sanitized_authentication(private_client, setup, caplog):
    caplog.set_level("INFO", logger="uvicorn.error")
    login = "/api/v1/auth/login"
    logout = "/api/v1/auth/logout"
    username = "ops.demo"
    password = setup[1][username]
    valid = {"username": username, "password": password}
    for headers in (
        {"Origin": "http://another.example"}, {"Origin": "null"}, {"Sec-Fetch-Site": "same-site"},
        {"Sec-Fetch-Site": "cross-site"},
    ):
        rejected = await private_client.post(login, json=valid, headers=headers)
        assert rejected.status_code == 403
        assert rejected.headers["cache-control"] == "no-store"
    assert "skyconnect_session" not in private_client.cookies
    failed = await private_client.post(login, json={**valid, "password": "fictional-incorrect"})
    assert failed.status_code == 401 and failed.headers["cache-control"] == "no-store"
    allowed = await private_client.post(
        login, json=valid, headers={"Origin": "http://127.0.0.1", "Sec-Fetch-Site": "same-origin"},
    )
    assert allowed.status_code == 200
    token = allowed.cookies[auth.COOKIE]
    wrong_role = await private_client.get(ROLE_ROUTES["gate.demo"])
    assert wrong_role.status_code == 403 and wrong_role.headers["cache-control"] == "no-store"
    validation = await private_client.post("/api/v1/gate/itinerary", json={})
    assert validation.status_code == 422 and validation.headers["cache-control"] == "no-store"
    assert (await private_client.post(logout, headers={"Origin": "http://another.example"})).status_code == 403
    assert (await private_client.get(ROLE_ROUTES[username])).status_code == 200
    signed_out = await private_client.post(logout)
    assert signed_out.status_code == 204 and signed_out.headers["cache-control"] == "no-store"
    assert (await private_client.get(ROLE_ROUTES[username])).status_code == 401
    for event in ("authentication succeeded", "authentication unsuccessful", "session invalidated",
                  "authorization rejected", "Rejected cross-origin"):
        assert event in caplog.text
    assert all(value not in caplog.text for value in (username, password, token, "fictional-incorrect"))
