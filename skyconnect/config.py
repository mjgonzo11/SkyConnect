"""Runtime settings shared by the API and database commands."""

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    private_port: int = 8000

    @classmethod
    def from_environment(cls) -> "Settings":
        return cls(
            Path(os.environ.get("SKYCONNECT_DATA_DIR", "var")).resolve(),
            int(os.environ.get("SKYCONNECT_PRIVATE_PORT", "8000")),
        )

    @property
    def private_api_url(self) -> str:
        return f"http://127.0.0.1:{self.private_port}"

    @property
    def credentials_file(self) -> Path:
        return self.data_dir / "credentials.json"

    @property
    def operational_db(self) -> Path:
        return self.data_dir / "operational.sqlite3"

    @property
    def historical_db(self) -> Path:
        return self.data_dir / "historical.sqlite3"
