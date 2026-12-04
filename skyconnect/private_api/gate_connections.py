"""Server-side itinerary overlay and fictional connection policy."""

from datetime import datetime, timedelta

from skyconnect.integrations.legacy_contract import Itinerary


def assessment(inbound: dict, outbound: dict, threshold: int) -> dict:
    result = {"airport": inbound["destination"], "state": "cannot_assess", "minutes": None}
    if inbound["destination"] != outbound["origin"] or inbound["sequence"] + 1 != outbound["sequence"]:
        return {**result, "detail": "Insufficient information: itinerary ordering or connection airport is inconsistent."}
    if "cancelled" in (inbound["status"], outbound["status"]):
        return {**result, "state": "potentially_missed", "detail": "A flight in this connection is cancelled."}
    arrival = timing(inbound, "arrival")
    departure = timing(outbound, "departure")
    for leg in (inbound, outbound):
        start = leg["scheduled_departure"]
        end = leg["scheduled_arrival"]
        if start is not None and end is not None and start >= end:
            return {**result, "detail": "Insufficient information: a segment has inconsistent scheduled times."}
    if not arrival or not departure:
        return {**result, "detail": "Insufficient information: applicable arrival or departure time is unavailable."}
    gap = departure - arrival
    result["minutes"] = round(gap.total_seconds() / 60, 1)
    if gap < timedelta(0):
        return {**result, "state": "potentially_missed", "detail": "The onward flight is due before inbound arrival."}
    if gap < timedelta(minutes=threshold):
        return {**result, "state": "requires_review", "detail": f"Connection is below the {threshold}-minute demo threshold."}
    return {**result, "state": "sufficient", "detail": f"Connection appears sufficient under the {threshold}-minute demo policy."}


def timing(segment: dict, direction: str):
    if segment["source"] == "operational_unavailable":
        return None
    estimate = segment[f"estimated_{direction}"]
    if estimate is not None:
        return estimate
    if segment["status"] in {"delayed", "departed"}:
        return None
    return segment[f"scheduled_{direction}"]


def combine(itinerary: Itinerary, operations: dict, threshold: int) -> dict:
    legs = []
    for segment in itinerary.segments:
        leg = segment.model_dump(exclude={"operational_id"})
        leg.update(status=None, gate=None, gate_airport=None, estimated_departure=None, estimated_arrival=None)
        current = operations.get(segment.operational_id)
        times = {}
        if current and (
            current["flight_number"], current["origin_code"], current["destination_code"],
        ) == (segment.flight_number, segment.origin, segment.destination):
            try:
                for field in ("scheduled_departure", "scheduled_arrival", "estimated_departure", "estimated_arrival"):
                    value = current[f"{field}_utc"]
                    parsed = datetime.fromisoformat(value) if value else None
                    if parsed is not None and parsed.utcoffset() is None:
                        raise ValueError("Operational timestamps require an offset")
                    times[field] = parsed
            except (ValueError, OverflowError):
                times.clear()
        if times:
            leg.update(times)
            leg.update({key: current[key] for key in ("status", "gate", "gate_airport")})
            leg["source"] = "skyconnect"
        else:
            leg["source"] = "operational_unavailable" if segment.operational_id else "legacy_schedule"
        legs.append(leg)
    if [leg["sequence"] for leg in legs] != list(range(1, len(legs) + 1)):
        connections = [{"airport": None, "state": "cannot_assess", "minutes": None,
                        "detail": "Insufficient information: itinerary segments are out of order."}]
    else:
        connections = [assessment(inbound, outbound, threshold) for inbound, outbound in zip(legs, legs[1:])]
    return {"reference": itinerary.reference, "segments": legs, "connections": connections}
