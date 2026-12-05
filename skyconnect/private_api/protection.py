"""Response and diagnostic policy shared by the private and legacy APIs."""

import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

logger = logging.getLogger("uvicorn.error")


def protect_api(app: FastAPI, *, browser_requests: bool = False) -> None:
    @app.middleware("http")
    async def protect(request: Request, call_next):
        if not request.url.path.startswith("/api/v1/"):
            return await call_next(request)
        if browser_requests and request.method not in {"GET", "HEAD", "OPTIONS"}:
            origin = request.headers.get("origin")
            site = request.headers.get("sec-fetch-site")
            expected = f"{request.url.scheme}://{request.url.netloc}"
            if (origin is not None and origin != expected) or site in {"cross-origin", "cross-site", "same-site"}:
                logger.warning("Rejected cross-origin browser request")
                return JSONResponse({"detail": "Browser request origin is not allowed"}, status_code=403,
                                    headers={"Cache-Control": "no-store"})
        try:
            response = await call_next(request)
        except Exception:
            logger.error("Unexpected API failure")
            response = JSONResponse({"detail": "Service request failed"}, status_code=500)
        response.headers["Cache-Control"] = "no-store"
        if response.status_code in (401, 403):
            logger.info("API authentication or authorization rejected (%d)", response.status_code)
        return response
