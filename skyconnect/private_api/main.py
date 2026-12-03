"""FastAPI entry point and health endpoints."""

import sqlite3

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from skyconnect.config import Settings
from skyconnect.data.database import SCHEMA_VERSION, connect
from skyconnect.private_api.auth import Sessions, auth_router
from skyconnect.private_api.views import views_router
from skyconnect.web.screens import install_screens


def create_app(settings: Settings | None = None) -> FastAPI:
    config = settings or Settings.from_environment()
    app = FastAPI(title="SkyConnect Private API")
    sessions = Sessions(config.credentials_file)
    app.include_router(auth_router(sessions))
    app.include_router(views_router(config, sessions))
    install_screens(app, ("crew", "gate"))

    @app.exception_handler(RequestValidationError)
    async def invalid_request(_request: Request, _error: RequestValidationError) -> JSONResponse:
        return JSONResponse({"detail": "Invalid request data"}, status_code=422)

    @app.get("/api/v1/health/live")
    def liveness() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/v1/health/ready")
    def readiness() -> dict[str, str]:
        try:
            for path, table in (
                (config.operational_db, "flights"),
                (config.historical_db, "historical_events"),
            ):
                with connect(path, read_only=True) as connection:
                    version = connection.execute("PRAGMA user_version").fetchone()[0]
                    if version != SCHEMA_VERSION:
                        raise sqlite3.DatabaseError("Unexpected schema version")
                    connection.execute(f"SELECT 1 FROM {table} LIMIT 1").fetchone()
        except sqlite3.Error:
            raise HTTPException(status_code=503, detail="Database unavailable") from None
        return {"status": "ready"}

    return app


app = create_app()
