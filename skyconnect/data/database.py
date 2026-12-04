"""SQLite connections and versioned, transactional schema initialization."""

import sqlite3
from contextlib import contextmanager
from importlib.resources import files
from pathlib import Path
from typing import Iterator

from skyconnect.config import Settings

OPERATIONAL_SCHEMA_VERSION = 4
HISTORICAL_SCHEMA_VERSION = 1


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


def initialize(settings: Settings, *, operational_version: int = OPERATIONAL_SCHEMA_VERSION) -> None:
    if not 1 <= operational_version <= OPERATIONAL_SCHEMA_VERSION:
        raise ValueError("Unsupported operational migration target")
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    operational = ("operational.sql", "operational_v2.sql", "operational_v3.sql", "operational_v4.sql")
    for path, migrations in (
        (settings.operational_db, operational[:operational_version]),
        (settings.historical_db, ("historical.sql",)),
    ):
        with connect(path) as connection:
            connection.execute("PRAGMA journal_mode = WAL")
            with transaction(connection):
                version = connection.execute("PRAGMA user_version").fetchone()[0]
                if not 0 <= version <= len(migrations):
                    raise RuntimeError(f"Unsupported database schema version: {version}")
                for next_version, schema in enumerate(migrations[version:], version + 1):
                    ddl = files("skyconnect.data").joinpath("sql", schema).read_text(encoding="utf-8")
                    statement = ""
                    for line in ddl.splitlines(keepends=True):
                        statement += line
                        if sqlite3.complete_statement(statement):
                            connection.execute(statement)
                            statement = ""
                    if statement.strip():
                        raise RuntimeError(f"Incomplete SQL migration: {schema}")
                    connection.execute(f"PRAGMA user_version = {next_version}")
