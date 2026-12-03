"""SQLite connections and versioned, transactional schema initialization."""

import sqlite3
from contextlib import contextmanager
from importlib.resources import files
from pathlib import Path
from typing import Iterator

from skyconnect.config import Settings

SCHEMA_VERSION = 1


@contextmanager
def connect(path: Path, *, read_only: bool = False) -> Iterator[sqlite3.Connection]:
    connection = sqlite3.connect(
        path.resolve().as_uri() + "?mode=ro" if read_only else path,
        uri=read_only,
        timeout=5.0,
        isolation_level=None,
    )
    try:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        yield connection
    finally:
        connection.close()


@contextmanager
def transaction(connection: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    connection.execute("BEGIN IMMEDIATE")
    try:
        yield connection
        connection.commit()
    except BaseException:
        connection.rollback()
        raise


def initialize(settings: Settings) -> None:
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    for path, schema in (
        (settings.operational_db, "operational.sql"),
        (settings.historical_db, "historical.sql"),
    ):
        with connect(path) as connection:
            connection.execute("PRAGMA journal_mode = WAL")
            version = connection.execute("PRAGMA user_version").fetchone()[0]
            if version == SCHEMA_VERSION:
                continue
            if version != 0:
                raise RuntimeError(f"Unsupported database schema version: {version}")
            ddl = files("skyconnect.data").joinpath("sql", schema).read_text(encoding="utf-8")
            connection.executescript(
                f"BEGIN IMMEDIATE;\n{ddl}\nPRAGMA user_version = {SCHEMA_VERSION};\nCOMMIT;"
            )
