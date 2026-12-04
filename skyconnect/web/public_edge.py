"""Public passenger edge with one allowlisted private API route."""

import http.client
import json

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse

from skyconnect.config import Settings
from skyconnect.web.screens import install_screens


def create_edge(settings: Settings | None = None) -> FastAPI:
    config = settings or Settings.from_environment()
    app = FastAPI(title="SkyConnect Passenger", docs_url=None, redoc_url=None, openapi_url=None)
    install_screens(app, ("passenger",), config.refresh_seconds)

    @app.get("/api/v1/public/flights")
    def flights() -> JSONResponse:
        backend = http.client.HTTPConnection("127.0.0.1", config.private_port, timeout=3)
        try:
            backend.request("GET", "/api/v1/public/flights", headers={"Accept": "application/json"})
            response = backend.getresponse()
            if response.status != 200:
                raise HTTPException(503, "Flight information is temporarily unavailable")
            return JSONResponse(json.loads(response.read()), headers={"Cache-Control": "no-store"})
        except (OSError, http.client.HTTPException, ValueError):
            raise HTTPException(503, "Flight information is temporarily unavailable") from None
        finally:
            backend.close()

    return app


app = create_edge()
