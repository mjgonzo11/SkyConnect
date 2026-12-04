"""Private crew scheduling API, with identity and validation at the boundary."""

import sqlite3
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from skyconnect.config import Settings
from skyconnect.data.crew_scheduling import CrewScheduling
from skyconnect.data.database import connect
from skyconnect.data.flight_status import UpdateError
from skyconnect.private_api.auth import Sessions
from skyconnect.private_api.flight_status import FlightId

Identifier = Annotated[str, StringConstraints(min_length=1, max_length=96, pattern=r"^[A-Za-z0-9_-]+$")]
Reason = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]


class Command(BaseModel):
    model_config = ConfigDict(extra="forbid")
    request_id: UUID


class ScheduleCommand(Command):
    expected_revision: Annotated[int, Field(strict=True, ge=1, le=2**63 - 2)]


class AssignmentCommand(ScheduleCommand):
    slot_id: Identifier
    crew_id: Identifier
    reason: Reason


class IssueReport(Command):
    slot_id: Identifier
    reason: Reason


class IssueReview(ScheduleCommand):
    issue_id: Identifier
    state: Literal["acknowledged", "resolved"]
    reason: Reason


def crew_router(settings: Settings, sessions: Sessions) -> APIRouter:
    router = APIRouter(prefix="/api/v1", tags=["Crew scheduling"])
    scheduling = CrewScheduling(settings)
    prefix = "/ops/flights/{flight_id}/crew"

    def apply(request, flight_id, operation, command, role):
        identity = sessions.require(request, role)
        try:
            code, result = scheduling.mutate(
                operation, flight_id, identity.username, command.model_dump(mode="json"),
                crew_id=identity.crew_id,
            )
        except UpdateError as error:
            raise HTTPException(error.status, str(error)) from None
        except (sqlite3.Error, ValueError):
            raise HTTPException(503, "Scheduling could not be confirmed. Refresh before retrying.") from None
        return JSONResponse(result, status_code=code, headers={"Cache-Control": "no-store"})

    @router.get(prefix)
    def board(flight_id: FlightId, request: Request):
        sessions.require(request, "operations")
        try:
            with connect(settings.operational_db, read_only=True) as db:
                db.execute("BEGIN")
                result = scheduling.board(db, flight_id)
        except UpdateError as error:
            raise HTTPException(error.status, str(error)) from None
        except (sqlite3.Error, ValueError):
            raise HTTPException(503, "Crew scheduling information is temporarily unavailable.") from None
        return JSONResponse(result, headers={"Cache-Control": "no-store"})

    @router.post(prefix + "/schedule")
    def auto(flight_id: FlightId, command: ScheduleCommand, request: Request):
        return apply(request, flight_id, "auto", command, "operations")

    @router.post(prefix + "/assignments")
    def assign(flight_id: FlightId, command: AssignmentCommand, request: Request):
        return apply(request, flight_id, "manual", command, "operations")

    @router.post(prefix + "/issues/review")
    def review(flight_id: FlightId, command: IssueReview, request: Request):
        return apply(request, flight_id, "review", command, "operations")

    @router.post("/crew/me/flights/{flight_id}/issues")
    def report(flight_id: FlightId, command: IssueReport, request: Request):
        return apply(request, flight_id, "report", command, "crew")

    return router
