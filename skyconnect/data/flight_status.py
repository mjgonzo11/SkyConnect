"""Transactional flight status writes and persisted request receipts."""

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

from skyconnect.data.database import connect, transaction

TRANSITIONS = {
    "scheduled": {"delayed", "cancelled", "departed"},
    "delayed": {"scheduled", "cancelled", "departed"},
    "departed": {"arrived"},
    "cancelled": set(),
    "arrived": set(),
}


class UpdateError(Exception):
    def __init__(self, status: int, detail: str):
        super().__init__(detail)
        self.status = status


def utc_text(value: datetime) -> str:
    return value.astimezone(UTC).isoformat(timespec="microseconds").replace("+00:00", "Z")


def update_flight(path: Path, flight_id: str, command: dict, source: str, actor: str) -> dict:
    request_hash = hashlib.sha256(json.dumps(
        {"flight_id": flight_id, **command}, sort_keys=True,
    ).encode()).hexdigest()
    with connect(path) as connection, transaction(connection):
        receipt = connection.execute(
            """SELECT request_hash, after_json FROM flight_status_audit
               WHERE source = ? AND actor = ? AND request_id = ?""",
            (source, actor, command["request_id"]),
        ).fetchone()
        if receipt:
            if receipt["request_hash"] != request_hash:
                raise UpdateError(409, "Request ID is already associated with a different update.")
            return {"flight": json.loads(receipt["after_json"]), "duplicate": True}

        flight = connection.execute(
            """SELECT id, status, version, scheduled_departure_utc, estimated_departure_utc,
                      confirmed_at_utc, status_observed_at_utc FROM flights
               WHERE id = ? AND (origin_code = 'MIA' OR destination_code = 'MIA')""",
            (flight_id,),
        ).fetchone()
        if flight is None:
            raise UpdateError(404, "Miami flight not found.")
        if flight["version"] != command["expected_version"]:
            raise UpdateError(409, "Flight version is stale. Refresh and review the confirmed flight.")

        now = utc_text(datetime.now(UTC))
        previous_observation = flight["status_observed_at_utc"]
        observed = command.get("observed_at_utc")
        if observed is None:
            # The expected version orders manual commands even when the wall clock does not advance.
            observed = max(now, previous_observation or now)
        else:
            if observed > now:
                raise UpdateError(422, "Observation time cannot be in the future.")
            if previous_observation and observed <= previous_observation:
                raise UpdateError(409, "Observation predates or matches the last accepted update.")
        status, estimate = command["status"], command["estimated_departure_utc"]
        if status != flight["status"] and status not in TRANSITIONS[flight["status"]]:
            raise UpdateError(409, f"Cannot change {flight['status']} to {status}.")
        if status == "delayed":
            if estimate is None or datetime.fromisoformat(estimate) <= datetime.fromisoformat(
                flight["scheduled_departure_utc"],
            ):
                raise UpdateError(422, "Delayed flights require an estimate after scheduled departure.")
        elif estimate is not None:
            raise UpdateError(422, "Estimated departure is only accepted for delayed flights.")
        if status == flight["status"]:
            if status != "delayed":
                raise UpdateError(409, "Same-status updates are only allowed to revise a delay estimate.")
            previous_estimate = flight["estimated_departure_utc"]
            if previous_estimate and datetime.fromisoformat(previous_estimate) == datetime.fromisoformat(estimate):
                raise UpdateError(409, "The requested state is already confirmed.")

        after = {
            "id": flight_id, "status": status, "version": flight["version"] + 1,
            "estimated_departure_utc": estimate, "confirmed_at_utc": now,
            "status_observed_at_utc": observed,
        }
        connection.execute(
            """UPDATE flights SET status = ?, estimated_departure_utc = ?, version = ?,
                                  confirmed_at_utc = ?, status_observed_at_utc = ? WHERE id = ?""",
            (status, estimate, after["version"], now, observed, flight_id),
        )
        audit = connection.execute(
            """INSERT INTO flight_status_audit
               (flight_id, source, actor, request_id, request_hash, reason, confirmed_at_utc, before_json, after_json)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (flight_id, source, actor, command["request_id"], request_hash, command["reason"],
             now, json.dumps(dict(flight)), json.dumps(after)),
        )
        event = {key: after[key] for key in ("status", "estimated_departure_utc", "confirmed_at_utc")}
        connection.execute(
            """INSERT INTO outbox_events
               (audit_id, event_type, flight_id, aggregate_version, occurred_at_utc, payload_json)
               VALUES (?, 'flight.status_changed', ?, ?, ?, ?)""",
            (audit.lastrowid, flight_id, after["version"], now, json.dumps(event)),
        )
    return {"flight": after, "duplicate": False}
