"""Manual and simulated-feed flight status commands."""

import re
import secrets
import sqlite3
from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Header, HTTPException, Path, Request
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from skyconnect.config import Settings
from skyconnect.data.flight_status import UpdateError, update_flight, utc_text
from skyconnect.private_api.auth import Sessions

FlightId = Annotated[str, Path(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")]
Timestamp = Annotated[str, Field(pattern=r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-]\d{2}:\d{2})$")]


class StatusCommand(BaseModel):
    model_config = ConfigDict(extra="forbid")

    request_id: UUID
    expected_version: Annotated[int, Field(strict=True, ge=1, le=2**63 - 2)]
    status: Literal["scheduled", "delayed", "cancelled", "departed", "arrived"]
    estimated_departure_utc: Timestamp | None = None
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]

    @field_validator("estimated_departure_utc")
    @classmethod
    def normalize_estimate(cls, value: str | None) -> str | None:
        return normalize_time(value) if value is not None else None


def normalize_time(value: str) -> str:
    try:
        return utc_text(datetime.fromisoformat(value))
    except (ValueError, OverflowError):
        raise ValueError("Expected a valid ISO 8601 timestamp with offset") from None


class FeedCommand(StatusCommand):
    observed_at_utc: Timestamp

    @field_validator("observed_at_utc")
    @classmethod
    def normalize_observation(cls, value: str) -> str:
        return normalize_time(value)


def flight_status_router(settings: Settings, sessions: Sessions) -> APIRouter:
    router = APIRouter(prefix="/api/v1", tags=["Flight status"])

    def apply(flight_id: str, command: StatusCommand, source: str, actor: str) -> dict:
        try:
            return update_flight(settings.operational_db, flight_id, command.model_dump(mode="json"), source, actor)
        except UpdateError as error:
            raise HTTPException(error.status, str(error)) from None
        except sqlite3.Error:
            raise HTTPException(503, "Flight update could not be confirmed. Refresh before retrying.") from None

    @router.patch("/ops/flights/{flight_id}/status")
    def manual(flight_id: FlightId, command: StatusCommand, request: Request) -> dict:
        identity = sessions.require(request, "operations")
        return apply(flight_id, command, "operations", identity.username)

    @router.post("/integrations/flights/{flight_id}/status")
    def feed(flight_id: FlightId, command: FeedCommand, authorization: Annotated[str | None, Header()] = None) -> dict:
        try:
            key = settings.feed_key_file.read_text(encoding="ascii").strip()
        except (OSError, UnicodeError):
            raise HTTPException(503, "Simulated feed credentials are unavailable.") from None
        expected = f"Bearer {key}".encode()
        if not re.fullmatch(r"[A-Za-z0-9_-]{32,128}", key):
            raise HTTPException(503, "Simulated feed credentials are unavailable.")
        if not secrets.compare_digest((authorization or "").encode(), expected):
            raise HTTPException(401, "A valid simulated feed credential is required.")
        return apply(flight_id, command, "simulated_feed", "miami-demo-feed")

    return router
