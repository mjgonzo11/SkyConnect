"""Serve the shared shell with a workspace-specific heading and API target."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

WEB_ROOT = Path(__file__).parent
SCREENS = {
    "passenger": ("/", "Flight information", "Check scheduled flights to and from Miami."),
    "crew": ("/crew", "Crew schedule", "Review your assigned flights and duty times."),
    "gate": ("/gate", "Gate agent workspace", "Review Miami flight statuses and gate assignments."),
}


def install_screens(app: FastAPI, roles: tuple[str, ...], refresh_seconds: int) -> None:
    template = (WEB_ROOT / "index.html").read_text(encoding="utf-8")
    app.mount("/assets", StaticFiles(directory=WEB_ROOT / "assets"), name="assets")
    navigation = "".join(
        f'<a href="{SCREENS[role][0]}">{SCREENS[role][1]}</a>' for role in roles
    )
    for role in roles:
        path, title, description = SCREENS[role]
        page = (template.replace("{{role}}", role)
                .replace("{{gate_script}}", '<script src="/assets/gate.js" defer></script>' if role == "gate" else "")
                .replace("{{refresh_seconds}}", str(refresh_seconds))
                .replace("{{title}}", title)
                .replace("{{description}}", description)
                .replace("{{navigation}}", navigation))

        def handler(content: str):
            def screen() -> HTMLResponse:
                return HTMLResponse(content, headers={"Cache-Control": "no-store"})
            return screen

        app.add_api_route(path, handler(page), methods=["GET"], include_in_schema=False)
