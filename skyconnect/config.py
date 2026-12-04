"""Runtime settings shared by the API and database commands."""

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    private_port: int = 8000
    refresh_seconds: int = 5
    minimum_rest_hours: int = 10
    maximum_duty_hours: int = 12
    legacy_port: int = 8012
    legacy_timeout_seconds: float = 2.0
    minimum_connection_minutes: int = 45
    legacy_key_override: Path | None = None

    @classmethod
    def from_environment(cls) -> "Settings":
        key_path = os.environ.get("SKYCONNECT_LEGACY_KEY_FILE")
        return cls(
            Path(os.environ.get("SKYCONNECT_DATA_DIR", "var")).resolve(),
            int(os.environ.get("SKYCONNECT_PRIVATE_PORT", "8000")),
            max(1, min(300, int(os.environ.get("SKYCONNECT_REFRESH_SECONDS", "5")))),
            max(1, int(os.environ.get("SKYCONNECT_MINIMUM_REST_HOURS", "10"))),
            max(1, int(os.environ.get("SKYCONNECT_MAXIMUM_DUTY_HOURS", "12"))),
            int(os.environ.get("SKYCONNECT_LEGACY_PORT", "8012")),
            max(.1, min(5.0, float(os.environ.get("SKYCONNECT_LEGACY_TIMEOUT_SECONDS", "2")))),
            max(1, int(os.environ.get("SKYCONNECT_MINIMUM_CONNECTION_MINUTES", "45"))),
            Path(key_path).resolve() if key_path else None,
        )

    @property
    def private_api_url(self) -> str:
        return f"http://127.0.0.1:{self.private_port}"

    @property
    def credentials_file(self) -> Path:
        return self.data_dir / "credentials.json"

    @property
    def feed_key_file(self) -> Path:
        return self.data_dir / "feed.key"

    @property
    def legacy_key_file(self) -> Path:
        return self.legacy_key_override if self.legacy_key_override is not None else self.data_dir / "legacy.key"

    @property
    def operational_db(self) -> Path:
        return self.data_dir / "operational.sqlite3"

    @property
    def historical_db(self) -> Path:
        return self.data_dir / "historical.sqlite3"
