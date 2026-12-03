"""Local sorting, filtering and summarization of already retrieved flights."""

from collections import Counter


def visible_flights(
    flights: list[dict], query: str, status: str, sort_key: str, descending: bool,
) -> list[dict]:
    search = query.strip().casefold()
    fields = ("flight_number", "origin_code", "destination_code", "gate")
    filtered = [
        row for row in flights
        if (status == "All statuses" or row["status"] == status)
        and any(search in (row[field] or "").casefold() for field in fields)
    ]
    return sorted(filtered, key=lambda row: row[sort_key] or "", reverse=descending)


def summary(flights: list[dict], total: int) -> str:
    counts = Counter(row["status"] for row in flights)
    return f"{len(flights)} of {total} flights  |  {counts['delayed']} delayed  |  {counts['cancelled']} cancelled"
