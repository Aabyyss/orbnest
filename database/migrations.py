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

LATEST_VERSION = 4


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


def _migration_003_review_archive_search(conn: sqlite3.Connection) -> None:
    """Spaced-repetition columns, task archiving, and full-text chunk search."""
    # SM-2 scheduling for the flashcards that documents already produce.
    _add_column(conn, "document_flashcards", "ease", "REAL NOT NULL DEFAULT 2.5")
    _add_column(conn, "document_flashcards", "interval_days", "INTEGER NOT NULL DEFAULT 0")
    _add_column(conn, "document_flashcards", "repetitions", "INTEGER NOT NULL DEFAULT 0")
    # NULL due_date means "never reviewed, due now", which keeps older cards usable.
    _add_column(conn, "document_flashcards", "due_date", "TEXT")
    _add_column(conn, "document_flashcards", "last_reviewed", "TEXT")

    # Completed tasks can be retired without losing them.
    _add_column(conn, "tasks", "archived_at", "TEXT")
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_tasks_archived ON tasks(archived_at)"
    )

    # Full-text search over document chunks. FTS5 ships with Python's sqlite3 on
    # Windows/macOS/Linux, but an unusual build may lack it — then the keyword
    # scorer in document_service keeps working unchanged.
    try:
        conn.execute(
            """
            CREATE VIRTUAL TABLE IF NOT EXISTS document_chunks_fts USING fts5(
                chunk_text,
                content='document_chunks',
                content_rowid='id'
            )
            """
        )
        conn.executescript(
            """
            CREATE TRIGGER IF NOT EXISTS document_chunks_ai AFTER INSERT ON document_chunks BEGIN
                INSERT INTO document_chunks_fts(rowid, chunk_text) VALUES (new.id, new.chunk_text);
            END;

            CREATE TRIGGER IF NOT EXISTS document_chunks_ad AFTER DELETE ON document_chunks BEGIN
                INSERT INTO document_chunks_fts(document_chunks_fts, rowid, chunk_text)
                VALUES ('delete', old.id, old.chunk_text);
            END;

            CREATE TRIGGER IF NOT EXISTS document_chunks_au AFTER UPDATE ON document_chunks BEGIN
                INSERT INTO document_chunks_fts(document_chunks_fts, rowid, chunk_text)
                VALUES ('delete', old.id, old.chunk_text);
                INSERT INTO document_chunks_fts(rowid, chunk_text) VALUES (new.id, new.chunk_text);
            END;
            """
        )
        existing_rows = conn.execute("SELECT COUNT(*) FROM document_chunks_fts").fetchone()[0]
        if not existing_rows:
            conn.execute(
                "INSERT INTO document_chunks_fts(rowid, chunk_text) SELECT id, chunk_text FROM document_chunks"
            )
    except sqlite3.OperationalError:
        # No FTS5 in this SQLite build: search falls back to the scorer.
        pass


def _migration_004_hydration(conn: sqlite3.Connection) -> None:
    """Water log behind the hydration reminders."""
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS hydration_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            amount_ml INTEGER NOT NULL CHECK(amount_ml > 0),
            logged_at TEXT NOT NULL,
            date TEXT NOT NULL -- ISO-8601 YYYY-MM-DD, for cheap daily totals
        );

        CREATE INDEX IF NOT EXISTS idx_hydration_logs_date ON hydration_logs(date);
        """
    )


MIGRATIONS: Dict[int, Callable[[sqlite3.Connection], None]] = {
    1: _migration_001_baseline,
    2: _migration_002_recurring_and_preferences,
    3: _migration_003_review_archive_search,
    4: _migration_004_hydration,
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
