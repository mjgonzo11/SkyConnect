"""Bounded, fixed-loopback client for the reservation service."""

import http.client
from json import dumps

from skyconnect.config import Settings
from skyconnect.integrations.legacy_contract import Inventory, Itinerary
from skyconnect.integrations.service_key import service_key

MAX_RESPONSE_BYTES = 65536


class LegacyUnavailable(Exception):
    """Upstream contract, credentials or transport unavailable."""


class LegacyMissing(Exception):
    """The requested resource was not found at the reservation service."""


class LegacyAdapter:
    def __init__(self, settings: Settings):
        self.settings = settings

    def _read(self, method, path, model, body=None):
        connection = http.client.HTTPConnection(
            "127.0.0.1", self.settings.legacy_port, timeout=self.settings.legacy_timeout_seconds,
        )
        try:
            headers = {"Authorization": f"Bearer {service_key(self.settings.legacy_key_file)}",
                       "Accept": "application/json"}
            if body is not None:
                headers["Content-Type"] = "application/json"
            connection.request(method, path, dumps(body).encode() if body is not None else None, headers)
            response = connection.getresponse()
            if response.status == 404:
                raise LegacyMissing
            if response.status != 200 or response.headers.get_content_type() != "application/json":
                raise LegacyUnavailable
            payload = response.read(MAX_RESPONSE_BYTES + 1)
            if len(payload) > MAX_RESPONSE_BYTES:
                raise LegacyUnavailable
            return model.model_validate_json(payload)
        except (OSError, ValueError, http.client.HTTPException):
            raise LegacyUnavailable from None
        finally:
            connection.close()

    def inventory(self, flight_id: str) -> Inventory:
        inventory = self._read("GET", f"/api/v1/inventory/{flight_id}", Inventory)
        if inventory.flight_id != flight_id:
            raise LegacyUnavailable
        return inventory

    def itinerary(self, reference: str) -> Itinerary:
        itinerary = self._read("POST", "/api/v1/itineraries/lookup", Itinerary, {"reference": reference})
        if itinerary.reference != reference or not any(
            "MIA" in (leg.origin, leg.destination) for leg in itinerary.segments
        ):
            raise LegacyUnavailable
        return itinerary
