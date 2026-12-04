"""Public passenger edge with explicitly allowlisted private API routes."""

import http.client
import json

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse

from skyconnect.config import Settings
from skyconnect.web.screens import install_screens


def create_edge(settings: Settings | None = None) -> FastAPI:
    config = settings or Settings.from_environment()
    app = FastAPI(title="SkyConnect Passenger", docs_url=None, redoc_url=None, openapi_url=None)
    install_screens(app, ("passenger",), config.refresh_seconds)

    def forward(path: str, unavailable: str) -> JSONResponse:
        backend = http.client.HTTPConnection("127.0.0.1", config.private_port, timeout=3)
        try:
            backend.request("GET", path, headers={"Accept": "application/json"})
            response = backend.getresponse()
            if response.status != 200:
                raise HTTPException(503, unavailable)
            return JSONResponse(json.loads(response.read()), headers={"Cache-Control": "no-store"})
        except (OSError, http.client.HTTPException, ValueError):
            raise HTTPException(503, unavailable) from None
        finally:
            backend.close()

    @app.get("/api/v1/public/flights")
    def flights() -> JSONResponse:
        return forward("/api/v1/public/flights", "Flight information is temporarily unavailable")

    @app.get("/api/v1/public/notifications")
    def notifications(limit: int = Query(default=25, ge=1, le=100)) -> JSONResponse:
        return forward(f"/api/v1/public/notifications?limit={limit}", "Notifications are temporarily unavailable")

    return app


app = create_edge()
