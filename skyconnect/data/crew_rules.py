"""UTC interval rules for the fictional crew scheduling policies."""

from datetime import UTC, datetime, timedelta

Interval = tuple[datetime, datetime]


def instant(value: str) -> datetime:
    timestamp = datetime.fromisoformat(value)
    if timestamp.tzinfo is None:
        raise ValueError("Crew timestamps require a UTC offset")
    return timestamp.astimezone(UTC)


def interval(row) -> Interval:
    start, end = instant(row["starts_at_utc"]), instant(row["ends_at_utc"])
    if start >= end:
        raise ValueError("Crew interval end must follow its start")
    return start, end


def merged(periods: list[Interval]) -> list[Interval]:
    result: list[Interval] = []
    for start, end in sorted(periods):
        if result and result[-1][1] >= start:
            result[-1] = (result[-1][0], max(result[-1][1], end))
        else:
            result.append((start, end))
    return result


def overlaps(left: Interval, right: Interval) -> bool:
    return left[0] < right[1] and right[0] < left[1]


def policy_problems(proposal: Interval, history: list[Interval], rest: timedelta, duty: timedelta) -> list[str]:
    combined = merged([*history, proposal])
    index = next(i for i, (start, end) in enumerate(combined) if start <= proposal[0] and end >= proposal[1])
    start, end = combined[index]
    problems = []
    if end - start > duty:
        problems.append("excessive_duty")
    if (index > 0 and start - combined[index - 1][1] < rest
            or index + 1 < len(combined) and combined[index + 1][0] - end < rest):
        problems.append("insufficient_rest")
    return problems


def workload(periods: list[Interval], start: datetime) -> float:
    """Total unique assigned time in the seven days before the proposed duty."""
    beginning = start - timedelta(days=7)
    return sum(
        (min(end, start) - max(begin, beginning)).total_seconds()
        for begin, end in merged(periods) if begin < start and end > beginning
    )
