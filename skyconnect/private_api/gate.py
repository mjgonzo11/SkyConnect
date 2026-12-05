"""Gate-only flight operations and reservation lookups."""

import sqlite3
from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse

from skyconnect.config import Settings
from skyconnect.data.gate_views import gate_operations
from skyconnect.integrations.legacy_adapter import LegacyAdapter, LegacyMissing, LegacyUnavailable
from skyconnect.integrations.legacy_contract import BookingLookup
from skyconnect.private_api.auth import Sessions
from skyconnect.private_api.flight_status import FlightId
from skyconnect.private_api.gate_connections import combine

from skyconnect.private_api.protection import logger

PRIVATE = {"Cache-Control": "no-store"}


def gate_router(settings: Settings, sessions: Sessions) -> APIRouter:
    router = APIRouter(prefix="/api/v1/gate", tags=["Gate assistance"])
    legacy = LegacyAdapter(settings)

    @router.get("/operations")
    def operations(request: Request, response: Response):
        sessions.require(request, "gate")
        try:
            flights = gate_operations(settings.operational_db)
        except sqlite3.Error:
            raise HTTPException(503, "Flight information is temporarily unavailable.", headers=PRIVATE) from None
        response.headers.update(PRIVATE)
        return {"hub": "MIA", "flights": flights}

    @router.get("/flights/{flight_id}/inventory")
    def inventory(flight_id: FlightId, request: Request, response: Response):
        sessions.require(request, "gate")
        try:
            if not gate_operations(settings.operational_db, flight_id):
                raise LegacyMissing
            data = legacy.inventory(flight_id)
        except LegacyMissing:
            raise HTTPException(404, "Flight inventory not found.", headers=PRIVATE) from None
        except sqlite3.Error:
            raise HTTPException(503, "Flight information is temporarily unavailable.", headers=PRIVATE) from None
        except LegacyUnavailable:
            logger.warning("Legacy integration unavailable")
            raise HTTPException(503, "Seat inventory is unavailable from the legacy service.", headers=PRIVATE) from None
        cabins = [{**row.model_dump(), "available": row.capacity - row.reserved} for row in data.cabins]
        response.headers.update(PRIVATE)
        return {"flight_id": flight_id, "source": "legacy_reservations", "retrieved_at": datetime.now(UTC),
                **{key: sum(row[key] for row in cabins) for key in ("capacity", "reserved", "available")},
                "cabins": cabins}

    @router.post("/itinerary")
    def itinerary(command: BookingLookup, request: Request):
        sessions.require(request, "gate")
        try:
            data = legacy.itinerary(command.reference)
        except LegacyMissing:
            raise HTTPException(404, "Booking not found.", headers=PRIVATE) from None
        except LegacyUnavailable:
            logger.warning("Legacy integration unavailable")
            raise HTTPException(503, "Legacy itinerary service is unavailable. Try again later.", headers=PRIVATE) from None
        try:
            current = {row["id"]: row for row in gate_operations(settings.operational_db)}
        except sqlite3.Error:
            current = {}
        result = combine(data, current, settings.minimum_connection_minutes)
        result["retrieved_at"] = datetime.now(UTC)
        return JSONResponse(jsonable_encoder(result), headers=PRIVATE)

    return router
