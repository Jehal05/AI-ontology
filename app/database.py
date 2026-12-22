"""SQLite connection and versioned migrations.

To change the schema, add app/migrations/002_<name>.sql. Never edit a migration
that a teammate has already run. PRAGMA user_version holds the version.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

FILE_NAME = "docintel.db"
MIGRATIONS = Path(__file__).parent / "migrations"


def connect(path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(path, timeout=10, isolation_level=None)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")  # Needed on every connection.
    connection.execute("PRAGMA journal_mode = WAL")
    return connection


def migrate(path: Path) -> int:
    """Apply every migration not yet applied. Returns the schema version."""
    connection = connect(path)
    try:
        version = connection.execute("PRAGMA user_version").fetchone()[0]
        for script in sorted(MIGRATIONS.glob("*.sql")):
            number = int(script.name.split("_")[0])
            if number <= version:
                continue
            try:
                # One transaction: a migration applies completely or not at all.
                connection.executescript(
                    f"BEGIN IMMEDIATE;\n{script.read_text(encoding='utf-8')}\n"
                    f"PRAGMA user_version = {number};\nCOMMIT;"
                )
            except sqlite3.Error:
                if connection.in_transaction:
                    connection.execute("ROLLBACK")
                raise
            version = number
        return version
    finally:
        connection.close()
