"""Runtime settings shared by the API and database commands."""

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    data_dir: Path

    @classmethod
    def from_environment(cls) -> "Settings":
        return cls(Path(os.environ.get("SKYCONNECT_DATA_DIR", "var")).resolve())

    @property
    def operational_db(self) -> Path:
        return self.data_dir / "operational.sqlite3"

    @property
    def historical_db(self) -> Path:
        return self.data_dir / "historical.sqlite3"
