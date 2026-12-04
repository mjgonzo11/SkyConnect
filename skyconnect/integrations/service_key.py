"""Read a local service credential without logging it."""

import re
from pathlib import Path


def service_key(path: Path) -> str:
    value = path.read_text(encoding="ascii").strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{32,128}", value):
        raise ValueError("Invalid service credential")
    return value
