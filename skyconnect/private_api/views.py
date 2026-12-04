"""Central HTTP entry points for authorized JSON projections."""

import sqlite3

from fastapi import APIRouter, HTTPException, Request, Response

from skyconnect.config import Settings
from skyconnect.data.crew_scheduling import CrewScheduling
from skyconnect.data.database import connect
from skyconnect.data.views import crew_schedule, miami_flights
from skyconnect.private_api.auth import Sessions


def views_router(settings: Settings, sessions: Sessions) -> APIRouter:
    router = APIRouter(prefix="/api/v1", tags=["Miami workspaces"])
    scheduling = CrewScheduling(settings)

    def flight_board(response: Response, *, operations: bool = False) -> dict:
        response.headers["Cache-Control"] = "no-store"
        try:
            return {"hub": "MIA", "flights": miami_flights(settings.operational_db, operations=operations)}
        except sqlite3.Error:
            raise HTTPException(503, "Flight information is temporarily unavailable") from None

    @router.get("/public/flights")
    def public_flights(response: Response) -> dict:
        return flight_board(response)

    @router.get("/crew/me/schedule")
    def schedule(request: Request, response: Response) -> dict:
        identity = sessions.require(request, "crew")
        response.headers["Cache-Control"] = "no-store"
        try:
            with connect(settings.operational_db, read_only=True) as db:
                db.execute("BEGIN")
                return {"hub": "MIA", "assignments": crew_schedule(db, identity.crew_id),
                        **scheduling.crew_view(db, identity.crew_id)}
        except (sqlite3.Error, ValueError):
            raise HTTPException(503, "Crew schedule is temporarily unavailable") from None

    @router.get("/gate/flights")
    def gate_flights(request: Request, response: Response) -> dict:
        sessions.require(request, "gate")
        return flight_board(response)

    @router.get("/ops/flights")
    def operations_flights(request: Request, response: Response) -> dict:
        sessions.require(request, "operations")
        return flight_board(response, operations=True)

    return router
