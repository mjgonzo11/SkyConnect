"""Explicit role and recipient projections for durable notifications."""

import sqlite3
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query, Request, Response
from fastapi.responses import JSONResponse

from skyconnect.config import Settings
from skyconnect.data.database import connect, transaction
from skyconnect.data.flight_status import utc_text
from skyconnect.private_api.auth import Sessions

WORKSPACES = {"crew": "crew", "gate": "gate", "ops": "operations"}
NO_STORE = {"Cache-Control": "no-store"}
Limit = Annotated[int, Query(ge=1, le=100)]


def notifications_router(settings: Settings, sessions: Sessions) -> APIRouter:
    router = APIRouter(prefix="/api/v1", tags=["Notifications"])

    def scope(request, workspace):
        audience = WORKSPACES.get(workspace)
        if audience is None:
            raise HTTPException(404, "Notification workspace not found.", headers=NO_STORE)
        try:
            identity = sessions.require(request, audience)
        except HTTPException as error:
            raise HTTPException(error.status_code, error.detail, headers=NO_STORE) from None
        if audience == "crew" and not identity.crew_id:
            raise HTTPException(403, "Crew identity unavailable.", headers=NO_STORE)
        return audience, identity.crew_id if audience == "crew" else "", identity.username

    def retrieve(audience, recipient, user, limit):
        try:
            with connect(settings.operational_db, read_only=True) as db:
                records = [dict(row) for row in db.execute(
                    """SELECT n.id,n.category,n.flight_number,n.title,n.message,n.occurred_at_utc,
                              n.created_at_utc,r.read_at_utc
                       FROM notifications n LEFT JOIN notification_reads r
                         ON r.notification_id=n.id AND r.username=?
                       WHERE n.audience=? AND n.recipient=?
                       ORDER BY n.occurred_at_utc DESC,n.id DESC LIMIT ?""",
                    (user, audience, recipient, limit),
                )]
        except sqlite3.Error:
            raise HTTPException(503, "Notifications are temporarily unavailable.", headers=NO_STORE) from None
        for record in records:
            read_at = record.pop("read_at_utc")
            if audience != "public":
                record["read"] = read_at is not None
        return JSONResponse({"notifications": records, "retrieved_at_utc": utc_text(datetime.now(UTC))},
                            headers=NO_STORE)

    @router.get("/public/notifications")
    def public(limit: Limit = 25):
        return retrieve("public", "", "", limit)

    @router.get("/{workspace}/notifications")
    def staff(workspace: str, request: Request, limit: Limit = 25):
        return retrieve(*scope(request, workspace), limit)

    @router.post("/{workspace}/notifications/{notification_id}/read", status_code=204)
    def mark_read(workspace: str, notification_id: Annotated[int, Path(gt=0, le=2**63 - 1)], request: Request):
        audience, recipient, user = scope(request, workspace)
        try:
            with connect(settings.operational_db) as db, transaction(db):
                authorized = db.execute(
                    "SELECT 1 FROM notifications WHERE id=? AND audience=? AND recipient=?",
                    (notification_id, audience, recipient),
                ).fetchone()
                if not authorized:
                    raise HTTPException(404, "Notification not found.", headers=NO_STORE)
                db.execute(
                    """INSERT INTO notification_reads(notification_id, username, read_at_utc)
                       VALUES (?,?,?) ON CONFLICT(notification_id,username) DO NOTHING""",
                    (notification_id, user, utc_text(datetime.now(UTC))),
                )
        except sqlite3.Error:
            raise HTTPException(503, "Notification read state is temporarily unavailable.", headers=NO_STORE) from None
        return Response(status_code=204, headers=NO_STORE)

    return router
