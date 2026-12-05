"""Immutable event measures and shared CSV contract."""

import csv
from io import StringIO

FLIGHT = "event_type = 'flight.status_changed'"
DELAY = f"{FLIGHT} AND flight_status = 'delayed'"
ISSUE_REPORTED = "event_type = 'crew.scheduling_issue_reported'"
EXPRESSIONS = {
    "flight_status_updates": f"COUNT(CASE WHEN {FLIGHT} THEN 1 END)",
    "delay_events": f"COUNT(CASE WHEN {DELAY} THEN 1 END)",
    "distinct_delayed_flights": f"COUNT(DISTINCT CASE WHEN {DELAY} THEN flight_id END)",
    "cancellation_events": f"COUNT(CASE WHEN {FLIGHT} AND flight_status = 'cancelled' THEN 1 END)",
    "crew_assignment_creations": "COUNT(CASE WHEN event_type = 'crew.assignment_created' THEN 1 END)",
    "crew_reassignments": "COUNT(CASE WHEN event_type = 'crew.assignment_changed' THEN 1 END)",
    "staffing_shortage_events": f"COUNT(CASE WHEN {ISSUE_REPORTED} AND issue_kind = 'no_eligible_crew' THEN 1 END)",
    "crew_rest_warnings": "COUNT(CASE WHEN event_type = 'crew.rest_violation_detected' THEN 1 END)",
    "crew_concerns_reported": f"COUNT(CASE WHEN {ISSUE_REPORTED} AND issue_kind = 'crew_concern' THEN 1 END)",
    "scheduling_issues_resolved": "COUNT(CASE WHEN event_type = 'crew.scheduling_issue_resolved' THEN 1 END)",
}
METRICS = tuple(EXPRESSIONS)


def totals(db, start: str, end: str) -> dict[str, int]:
    columns = ", ".join(f"{expression} AS {name}" for name, expression in EXPRESSIONS.items())
    return dict(db.execute(
        f"""SELECT {columns} FROM historical_events
            WHERE hub_code='MIA' AND producer IS NOT NULL AND event_local_date BETWEEN ? AND ?""",
        (start, end),
    ).fetchone())


def daily_csv(rows: list[dict]) -> str:
    buffer = StringIO(newline="")
    writer = csv.DictWriter(buffer, ("event_local_date", *METRICS))
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()
