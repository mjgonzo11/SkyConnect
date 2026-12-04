"""HTTP client for the operations workspace."""

import json
from http.cookiejar import CookieJar
from urllib.error import HTTPError, URLError
from urllib.request import HTTPCookieProcessor, ProxyHandler, Request, build_opener


class ApiError(Exception):
    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


class OperationsApi:
    def __init__(self, base_url: str):
        self.base_url = base_url
        self.cookies = CookieJar()
        self.opener = build_opener(ProxyHandler({}), HTTPCookieProcessor(self.cookies))

    def request(self, path: str, *, method: str = "GET", payload: dict | None = None):
        headers = {"Accept": "application/json"}
        data = None
        if payload is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(payload).encode()
        request = Request(self.base_url + path, data=data, headers=headers, method=method)
        try:
            with self.opener.open(request, timeout=3) as response:
                return None if response.status == 204 else json.load(response)
        except HTTPError as error:
            with error:
                try:
                    message = json.load(error).get("detail")
                except (ValueError, AttributeError):
                    message = None
            raise ApiError(message if isinstance(message, str) else "Request failed.", error.code) from None
        except (URLError, TimeoutError, OSError, ValueError):
            raise ApiError("SkyConnect is unavailable. Check the connection and try again.") from None

    def login(self, username: str, password: str) -> None:
        identity = self.request(
            "/api/v1/auth/login", method="POST", payload={"username": username, "password": password},
        )
        if identity["role"] != "operations":
            self.logout()
            raise ApiError("Use an operations account for this workspace.", 403)

    def flights(self) -> list[dict]:
        return self.request("/api/v1/ops/flights")["flights"]

    def update_flight(self, flight_id: str, payload: dict) -> dict:
        return self.request(f"/api/v1/ops/flights/{flight_id}/status", method="PATCH", payload=payload)

    def logout(self) -> None:
        try:
            self.request("/api/v1/auth/logout", method="POST")
        finally:
            self.cookies.clear()
