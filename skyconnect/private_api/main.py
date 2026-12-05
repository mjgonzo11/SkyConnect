"""FastAPI entry point and health endpoints."""

import sqlite3

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from skyconnect.config import Settings
from skyconnect.data.database import HISTORICAL_SCHEMA_VERSION, OPERATIONAL_SCHEMA_VERSION, connect
from skyconnect.private_api.auth import Sessions, auth_router
from skyconnect.private_api.crew_scheduling import crew_router
from skyconnect.private_api.flight_status import flight_status_router
from skyconnect.private_api.gate import gate_router
from skyconnect.private_api.notifications import notifications_router
from skyconnect.private_api.protection import protect_api
from skyconnect.private_api.reports import reports_router
from skyconnect.private_api.views import views_router
from skyconnect.web.screens import install_screens


def create_app(settings: Settings | None = None) -> FastAPI:
    config = settings or Settings.from_environment()
    app = FastAPI(title="SkyConnect Private API")
    protect_api(app, browser_requests=True)
    sessions = Sessions(config.credentials_file)
    app.include_router(auth_router(sessions))
    app.include_router(views_router(config, sessions))
    app.include_router(flight_status_router(config, sessions))
    app.include_router(crew_router(config, sessions))
    app.include_router(gate_router(config, sessions))
    app.include_router(notifications_router(config, sessions))
    app.include_router(reports_router(config, sessions))
    install_screens(app, ("crew", "gate"), config.refresh_seconds)

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request: Request, error: RequestValidationError) -> JSONResponse:
        detail = "Invalid request data"
        if request.url.path == "/api/v1/gate/itinerary":
            return JSONResponse(
                {"detail": "Invalid booking reference. Enter six letters or digits."},
                status_code=422, headers={"Cache-Control": "no-store"},
            )
        if request.url.path.endswith("/status"):
            messages = {
                "flight_id": "Use a valid flight identifier.",
                "status": "Choose scheduled, delayed, cancelled, departed or arrived.",
                "estimated_departure_utc": "Enter a valid departure timestamp with an explicit UTC offset.",
                "observed_at_utc": "Enter a valid observation timestamp with an explicit UTC offset.",
                "reason": "Enter a reason between 1 and 300 characters.",
                "expected_version": "Provide a positive integer flight version.",
                "request_id": "Provide a valid request UUID.",
            }
            for item in error.errors():
                field = item["loc"][-1]
                if field in messages:
                    detail = messages[field]
                    break
        return JSONResponse({"detail": detail}, status_code=422)

    @app.get("/api/v1/health/live")
    def liveness() -> dict[str, str]:
        return {"status": "ok"}

    def ready(stores) -> dict[str, str]:
        try:
            for path, table, expected_version in stores:
                with connect(path, read_only=True) as connection:
                    version = connection.execute("PRAGMA user_version").fetchone()[0]
                    if version != expected_version:
                        raise sqlite3.DatabaseError("Unexpected schema version")
                    connection.execute(f"SELECT 1 FROM {table} LIMIT 1").fetchone()
        except sqlite3.Error:
            raise HTTPException(status_code=503, detail="Database unavailable") from None
        return {"status": "ready"}

    @app.get("/api/v1/health/ready")
    def readiness() -> dict[str, str]:
        return ready(((config.operational_db, "flights", OPERATIONAL_SCHEMA_VERSION),
                      (config.historical_db, "historical_events", HISTORICAL_SCHEMA_VERSION)))

    @app.get("/api/v1/health/operations-ready")
    def operations_readiness() -> dict[str, str]:
        return ready(((config.operational_db, "flights", OPERATIONAL_SCHEMA_VERSION),))

    return app


app = create_app()
