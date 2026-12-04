"""Local flight feed process. Generate a key or demonstrate HTTP submissions."""

import argparse
import json
import secrets
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener
from uuid import uuid4

from skyconnect.config import Settings


def send_update(url: str, key: str, flight_id: str, payload: dict) -> tuple[int, dict]:
    request = Request(
        f"{url}/api/v1/integrations/flights/{flight_id}/status",
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST",
    )
    opener = build_opener(ProxyHandler({}))
    try:
        response = opener.open(request, timeout=5)
    except HTTPError as error:
        response = error
    with response:
        return response.code, json.load(response)


def generate_key(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("x", encoding="ascii") as output:
            output.write(secrets.token_urlsafe(32))
    except FileExistsError:
        print("Existing local feed key retained.")
    else:
        print("Generated an ignored local feed key.")


def demo(settings: Settings, expected_version: int) -> None:
    key = settings.feed_key_file.read_text(encoding="ascii").strip()
    observed = datetime.now(UTC)
    command = {
        "request_id": str(uuid4()), "expected_version": expected_version,
        "status": "delayed", "estimated_departure_utc": "2026-12-10T16:20:00Z",
        "reason": "Fictional feed reports a delayed departure",
        "observed_at_utc": observed.isoformat(),
    }
    scenarios = (
        ("valid", command, 200),
        ("duplicate", command, 200),
        ("stale", {
            **command, "request_id": str(uuid4()), "expected_version": expected_version + 1,
            "observed_at_utc": (observed - timedelta(minutes=1)).isoformat(),
        }, 409),
        ("invalid", {**command, "request_id": str(uuid4()), "status": "unknown"}, 422),
    )
    for label, payload, expected in scenarios:
        code, body = send_update(settings.private_api_url, key, "demo-371", payload)
        print(f"{label}: HTTP {code} {json.dumps(body)}")
        if code != expected or (label == "duplicate" and not body.get("duplicate")):
            raise SystemExit("Unexpected result. Start with a fresh seeded demo or review SC371's current state.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("setup", "demo"))
    parser.add_argument("--expected-version", type=int, default=1)
    args = parser.parse_args()
    settings = Settings.from_environment()
    if args.action == "setup":
        generate_key(settings.feed_key_file)
    else:
        try:
            demo(settings, args.expected_version)
        except (OSError, URLError, ValueError):
            raise SystemExit("The simulated feed could not reach the API or read its local key.") from None


if __name__ == "__main__":
    main()
