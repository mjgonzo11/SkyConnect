"""Independently deployed reservation and inventory HTTP service."""

import secrets
import sqlite3
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from skyconnect.config import Settings
from skyconnect.data.database import connect
from skyconnect.integrations.legacy_contract import BookingLookup, FlightKey, Inventory, Itinerary
from skyconnect.integrations.service_key import service_key
from skyconnect.legacy import store
from skyconnect.private_api.protection import protect_api


def create_app(path: Path | None = None, key_file: Path | None = None) -> FastAPI:
    database = path if path is not None else store.database_path()
    key_path = key_file if key_file is not None else Settings.from_environment().legacy_key_file
    app = FastAPI(title="SkyConnect Fictional Legacy Reservations", docs_url=None, redoc_url=None, openapi_url=None)

    protect_api(app)

    def verify(authorization: str = Header(default="")) -> None:
        try:
            expected = f"Bearer {service_key(key_path)}".encode()
        except (OSError, ValueError):
            raise HTTPException(503, "Legacy service authentication is unavailable.") from None
        if not secrets.compare_digest(authorization.encode(), expected):
            raise HTTPException(401, "Legacy service credential required.")

    @app.exception_handler(RequestValidationError)
    async def invalid(_request, _error):
        return JSONResponse({"detail": "Invalid request."}, status_code=422, headers={"Cache-Control": "no-store"})

    @app.get("/api/v1/health/live")
    def live():
        return {"status": "ok"}

    @app.get("/api/v1/health/ready")
    def ready():
        try:
            with connect(database, read_only=True) as db:
                if db.execute("PRAGMA user_version").fetchone()[0] != 1:
                    raise sqlite3.Error
                db.execute("SELECT 1 FROM bookings LIMIT 1").fetchone()
            service_key(key_path)
        except (sqlite3.Error, OSError, ValueError):
            raise HTTPException(503, "Legacy service is not ready.") from None
        return {"status": "ready"}

    @app.get("/api/v1/inventory/{flight_id}", dependencies=[Depends(verify)])
    def inventory(flight_id: FlightKey):
        try:
            cabins = store.inventory(database, flight_id)
        except sqlite3.Error:
            raise HTTPException(503, "Legacy inventory unavailable.") from None
        if not cabins:
            raise HTTPException(404, "Flight inventory not found.")
        payload = Inventory(flight_id=flight_id, cabins=cabins)
        return JSONResponse(payload.model_dump(mode="json"), headers={"Cache-Control": "no-store"})

    @app.post("/api/v1/itineraries/lookup", dependencies=[Depends(verify)])
    def lookup(command: BookingLookup):
        try:
            legs = store.itinerary(database, command.reference)
        except sqlite3.Error:
            raise HTTPException(503, "Legacy itinerary unavailable.") from None
        if not legs:
            raise HTTPException(404, "Booking not found.", headers={"Cache-Control": "no-store"})
        payload = Itinerary(reference=command.reference, segments=legs)
        return JSONResponse(payload.model_dump(mode="json"), headers={"Cache-Control": "no-store"})

    return app


app = create_app()
