"""Central HTTP entry points for authorized JSON projections."""

import sqlite3

from fastapi import APIRouter, HTTPException, Request, Response

from skyconnect.config import Settings
from skyconnect.data.views import crew_schedule, miami_flights
from skyconnect.private_api.auth import Sessions


def views_router(settings: Settings, sessions: Sessions) -> APIRouter:
    router = APIRouter(prefix="/api/v1", tags=["Miami workspaces"])

    @router.get("/public/flights")
    def public_flights(response: Response) -> dict:
        response.headers["Cache-Control"] = "no-store"
        try:
            return {"hub": "MIA", "flights": miami_flights(settings.operational_db)}
        except sqlite3.Error:
            raise HTTPException(503, "Flight information is temporarily unavailable") from None

    @router.get("/crew/me/schedule")
    def schedule(request: Request, response: Response) -> dict:
        identity = sessions.require(request, "crew")
        response.headers["Cache-Control"] = "no-store"
        try:
            return {"hub": "MIA", "assignments": crew_schedule(settings.operational_db, identity.crew_id)}
        except sqlite3.Error:
            raise HTTPException(503, "Crew schedule is temporarily unavailable") from None

    @router.get("/gate/flights")
    def gate_flights(request: Request, response: Response) -> dict:
        sessions.require(request, "gate")
        return public_flights(response)

    @router.get("/ops/flights")
    def operations_flights(request: Request, response: Response) -> dict:
        sessions.require(request, "operations")
        return public_flights(response)

    return router
