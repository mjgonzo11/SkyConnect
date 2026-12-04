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

    @classmethod
    def from_environment(cls) -> "Settings":
        return cls(
            Path(os.environ.get("SKYCONNECT_DATA_DIR", "var")).resolve(),
            int(os.environ.get("SKYCONNECT_PRIVATE_PORT", "8000")),
            max(1, min(300, int(os.environ.get("SKYCONNECT_REFRESH_SECONDS", "5")))),
            max(1, int(os.environ.get("SKYCONNECT_MINIMUM_REST_HOURS", "10"))),
            max(1, int(os.environ.get("SKYCONNECT_MAXIMUM_DUTY_HOURS", "12"))),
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
    def operational_db(self) -> Path:
        return self.data_dir / "operational.sqlite3"

    @property
    def historical_db(self) -> Path:
        return self.data_dir / "historical.sqlite3"
