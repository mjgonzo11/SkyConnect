"""Operations-only Miami reporting endpoints."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Request, Response
from fastapi.responses import JSONResponse

from skyconnect.config import Settings
from skyconnect.private_api.auth import Sessions
from skyconnect.reporting.export import ExportError
from skyconnect.reporting.metrics import daily_csv
from skyconnect.reporting.reports import report

NO_STORE = {"Cache-Control": "no-store"}
DateInput = Annotated[str, Query(pattern=r"^\d{4}-\d{2}-\d{2}$")]


def reports_router(settings: Settings, sessions: Sessions) -> APIRouter:
    router = APIRouter(prefix="/api/v1/ops/reports", tags=["Historical analytics"])

    def retrieve(request, start=None, end=None, *, include_daily=True):
        try:
            sessions.require(request, "operations")
        except HTTPException as error:
            raise HTTPException(error.status_code, error.detail, headers=NO_STORE) from None
        try:
            dates = [date.fromisoformat(value) for value in (start, end)] if start is not None else []
            return report(settings, *dates, include_daily=include_daily)
        except ValueError:
            raise HTTPException(422, "Use valid dates in an inclusive range of 1–90 days.", headers=NO_STORE) from None
        except ExportError:
            raise HTTPException(503, "Historical reporting is temporarily unavailable.", headers=NO_STORE) from None

    @router.get("/daily")
    def daily(request: Request, start: DateInput, end: DateInput):
        return JSONResponse(retrieve(request, start, end), headers=NO_STORE)

    @router.get("/summary")
    def summary(request: Request, start: DateInput, end: DateInput):
        return JSONResponse(retrieve(request, start, end, include_daily=False), headers=NO_STORE)

    @router.get("/status")
    def status(request: Request):
        return JSONResponse(retrieve(request), headers=NO_STORE)

    @router.get("/daily.csv")
    def csv_report(request: Request, start: DateInput, end: DateInput):
        result = retrieve(request, start, end)
        return Response(
            daily_csv(result["days"]).encode("utf-8-sig"), media_type="text/csv",
            headers={**NO_STORE, "Content-Disposition": f'attachment; filename="mia-{start}-{end}.csv"'},
        )

    return router
