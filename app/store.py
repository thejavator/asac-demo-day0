"""SQLite access (ARCHITECTURE.md, data model). No HTTP knowledge here."""
from __future__ import annotations

import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS tasks (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT    NOT NULL CHECK (length(title) BETWEEN 1 AND 200),
    done  INTEGER NOT NULL DEFAULT 0 CHECK (done IN (0, 1))
);
"""


def connect(db_path: str) -> sqlite3.Connection:
    """One connection per request; the caller commits and closes."""
    return sqlite3.connect(db_path, timeout=5)


def init_db(db_path: str) -> None:
    conn = connect(db_path)
    try:
        conn.executescript(SCHEMA)
        conn.commit()
    finally:
        conn.close()
