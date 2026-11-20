"""
Versioned schema migrations.

``init_db()`` used to run ``CREATE TABLE IF NOT EXISTS`` and nothing else, so a
new column or table could never reach a database that already existed. This
module adds a ``PRAGMA user_version`` ledger: every future schema change is a
numbered step, applied once, inside the same transaction that creates the base
tables.

Rules for adding a step:
  * never edit a step that has shipped — add a new higher-numbered one;
  * every step must be safe to run on a database that is already current;
  * bump ``LATEST_VERSION`` in the same change.
"""

from __future__ import annotations

import sqlite3
from typing import Callable, Dict

from datetime import datetime

LATEST_VERSION = 2


def _table_exists(conn: sqlite3.Connection, table: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (table,)
    ).fetchone()
    return row is not None


def _column_exists(conn: sqlite3.Connection, table: str, column: str) -> bool:
    if not _table_exists(conn, table):
        return False
    return any(row[1] == column for row in conn.execute(f"PRAGMA table_info({table})"))


def _add_column(conn: sqlite3.Connection, table: str, column: str, ddl: str) -> None:
    """Adds a column only when it is missing (SQLite has no IF NOT EXISTS here)."""
    if not _column_exists(conn, table, column):
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}")


# --------------------------------------------------------------------------- #
# Steps
# --------------------------------------------------------------------------- #

def _migration_001_baseline(conn: sqlite3.Connection) -> None:
    """Baseline marker for databases created before migrations existed."""
    # Nothing to change: the base schema in schema.py already covers it.
    return None


def _migration_002_recurring_and_preferences(conn: sqlite3.Connection) -> None:
    """Recurring commitments, app preferences, and the task link on sessions."""
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS recurring_rules (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kind TEXT NOT NULL CHECK(kind IN ('task', 'expense')),
            title TEXT NOT NULL,
            category TEXT NOT NULL DEFAULT '',
            amount REAL,
            priority TEXT NOT NULL DEFAULT 'Medium',
            frequency TEXT NOT NULL CHECK(frequency IN ('Daily', 'Weekly', 'Monthly')),
            weekday INTEGER,
            day_of_month INTEGER,
            start_date TEXT NOT NULL,
            last_run TEXT,
            is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1)),
            created_at TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_recurring_rules_active ON recurring_rules(is_active);

        CREATE TABLE IF NOT EXISTS app_settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        """
    )
    # Sessions can now name the task they were focused on.
    _add_column(conn, "study_sessions", "task_id", "INTEGER")


MIGRATIONS: Dict[int, Callable[[sqlite3.Connection], None]] = {
    1: _migration_001_baseline,
    2: _migration_002_recurring_and_preferences,
}


def current_version(conn: sqlite3.Connection) -> int:
    return int(conn.execute("PRAGMA user_version").fetchone()[0] or 0)


def run_migrations(conn: sqlite3.Connection) -> int:
    """Applies every pending step in order and returns the resulting version."""
    version = current_version(conn)
    for target in sorted(MIGRATIONS):
        if target <= version:
            continue
        MIGRATIONS[target](conn)
        # PRAGMA does not accept bound parameters; the value is an int from our map.
        conn.execute(f"PRAGMA user_version = {int(target)}")
        version = target
    return version


def schema_stamp(conn: sqlite3.Connection) -> str:
    """Small human-readable marker used by backups."""
    return f"v{current_version(conn)}@{datetime.now().isoformat()}"
