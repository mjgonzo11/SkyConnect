"""Shared HTTP payload definitions without persistence dependencies."""

from datetime import datetime
from typing import Annotated
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator

FlightKey = Annotated[str, StringConstraints(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")]
Airport = Annotated[str, StringConstraints(pattern=r"^[A-Z]{3}$")]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid")


class BookingLookup(Contract):
    reference: Annotated[str, StringConstraints(
        strip_whitespace=True, to_upper=True, pattern=r"^[A-Za-z0-9]{6}$",
    )]


class Cabin(Contract):
    cabin: Annotated[str, StringConstraints(min_length=1, max_length=30)]
    capacity: Annotated[int, Field(strict=True, ge=0)]
    reserved: Annotated[int, Field(strict=True, ge=0)]

    @model_validator(mode="after")
    def consistent(self):
        if self.reserved > self.capacity:
            raise ValueError("Reserved inventory exceeds capacity")
        return self


class Inventory(Contract):
    flight_id: FlightKey
    cabins: Annotated[list[Cabin], Field(min_length=1, max_length=12)]

    @model_validator(mode="after")
    def unique_cabins(self):
        if len({row.cabin for row in self.cabins}) != len(self.cabins):
            raise ValueError("Cabins must be unique")
        return self


class Segment(Contract):
    sequence: Annotated[int, Field(strict=True, ge=1)]
    flight_number: Annotated[str, StringConstraints(pattern=r"^[A-Z0-9]{2,8}$")]
    operational_id: FlightKey | None
    origin: Airport
    destination: Airport
    departure_zone: str
    arrival_zone: str
    scheduled_departure: AwareDatetime | None
    scheduled_arrival: AwareDatetime | None

    @field_validator("scheduled_departure", "scheduled_arrival", mode="before")
    @classmethod
    def iso_timestamp(cls, value):
        if value is not None and (not isinstance(value, str) or "T" not in value):
            raise ValueError("Expected an ISO 8601 timestamp")
        return datetime.fromisoformat(value) if value is not None else None

    @field_validator("departure_zone", "arrival_zone")
    @classmethod
    def valid_zone(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError):
            raise ValueError("Unknown timezone") from None
        return value


class Itinerary(BookingLookup):
    segments: Annotated[list[Segment], Field(min_length=1, max_length=12)]
