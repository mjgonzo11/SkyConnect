"""Validate producer data and construct explicit notification projections."""

import json
from datetime import UTC, datetime

CREW_TITLES = {
    "crew.assignment_created": "Crew assignment confirmed",
    "crew.assignment_changed": "Crew assignment changed",
    "crew.scheduling_issue_reported": "Scheduling issue reported",
    "crew.scheduling_issue_acknowledged": "Scheduling issue acknowledged",
    "crew.scheduling_issue_resolved": "Scheduling issue resolved",
    "crew.rest_violation_detected": "Crew rest warning",
}
FLIGHT_STATUS = {"scheduled", "delayed", "cancelled", "departed", "arrived"}
ISSUE_KINDS = {"crew_concern", "no_eligible_crew", "insufficient_rest", "excessive_duty"}


class InvalidEvent(ValueError):
    """Permanent, sanitized validation failure."""


def parse_time(value):
    if not isinstance(value, str):
        raise InvalidEvent("Invalid event timestamp")
    try:
        parsed = datetime.fromisoformat(value)
        if parsed.utcoffset() is None:
            raise ValueError
        return parsed.astimezone(UTC)
    except (ValueError, OverflowError):
        raise InvalidEvent("Invalid event timestamp") from None


def object_payload(raw):
    try:
        result = json.loads(raw)
    except (ValueError, TypeError, RecursionError):
        raise InvalidEvent("Invalid event payload") from None
    if not isinstance(result, dict):
        raise InvalidEvent("Invalid event payload")
    return result


def normalize(row, producer, flight_crew):
    parse_time(row["occurred_at_utc"])
    event_type = row["event_type"]
    if not ((producer == "flight" and event_type == "flight.status_changed")
            or (producer == "crew" and event_type in CREW_TITLES)):
        raise InvalidEvent("Unsupported producer event type")
    data = object_payload(row["payload_json"])
    if producer == "flight":
        status = data.get("status")
        if not isinstance(status, str) or status not in FLIGHT_STATUS:
            raise InvalidEvent("Invalid flight status event")
        estimate = data.get("estimated_departure_utc")
        if estimate is not None:
            parse_time(estimate)
        return {"status": status, "estimated_departure_utc": estimate, "crew_ids": flight_crew,
                "flight_number": row["flight_number"]}

    slot = data.get("slot_id")
    assignment = event_type.startswith("crew.assignment_")
    kind = data.get("kind")
    if not isinstance(slot, str) or not slot or (
        not assignment and (not isinstance(kind, str) or kind not in ISSUE_KINDS)
    ):
        raise InvalidEvent("Invalid crew event payload")
    audience = {}
    current = data.get("crew_id")
    if isinstance(current, str) and current and kind != "no_eligible_crew":
        audience[current] = "assigned" if assignment else "affected"
    if event_type == "crew.assignment_changed" and row["before_json"] not in (None, "null"):
        prior = object_payload(row["before_json"]).get("crew_id")
        if isinstance(prior, str) and prior and prior != current:
            audience[prior] = "removed"
    return {"kind": kind if isinstance(kind, str) else None, "recipients": audience,
            "flight_number": row["flight_number"]}


def notifications(event_type, payload):
    """Yield audience, recipient, category, title and display message."""
    number = payload["flight_number"]
    if event_type == "flight.status_changed":
        title = f"{number} flight status update"
        message = f"{number} was marked {payload['status']}."
        for audience in ("public", "gate", "operations"):
            yield audience, "", "flight_status", title, message
        for crew_id in payload["crew_ids"]:
            yield "crew", crew_id, "flight_status", title, message
        return

    title = CREW_TITLES[event_type]
    category = event_type.removeprefix("crew.")
    if payload["kind"] == "no_eligible_crew":
        title = "Staffing shortage" if event_type == "crew.scheduling_issue_reported" else f"{title} · Staffing shortage"
        yield "operations", "", category, title, f"{number}: {title.lower()}."
        return
    yield "operations", "", category, title, f"{number}: {title.lower()}."
    for crew_id, action in payload["recipients"].items():
        message = {
            "assigned": f"You were assigned to a crew slot on {number}.",
            "removed": f"You were removed from a crew slot on {number}.",
            "affected": f"{number}: {title.lower()} related to your schedule.",
        }[action]
        yield "crew", crew_id, category, title, message
