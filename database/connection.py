"""
Database Connection Manager
Provides thread-safe SQLite connection handling with context managers,
enabling foreign keys, WAL mode, and dict-like row factories.

The active database file is decided at runtime: each signed-in account gets its
own private SQLite file, so services never have to filter by user.
"""

import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Generator

from config.settings import DB_PATH

# Thread-local, not a module global: Streamlit runs one app session per thread,
# so a shared global would let two accounts signed in at the same time swap each
# other's database mid-request.
_state = threading.local()


def set_active_db(path: str | Path) -> Path:
    """Points every subsequent query in this thread at one user's database file."""
    resolved = Path(path)
    resolved.parent.mkdir(parents=True, exist_ok=True)
    _state.path = resolved
    return resolved


def active_db_path() -> Path:
    """The database file this session is using."""
    return Path(getattr(_state, "path", Path(DB_PATH)))


def db_signature() -> tuple:
    """
    A cheap fingerprint of the active database, used as a cache key.

    In WAL mode the committed data lands in the ``-wal`` file first, so the main
    file's mtime alone is not enough to notice a write.
    """
    path = active_db_path()
    parts: list = [str(path)]
    for candidate in (path, Path(f"{path}-wal")):
        try:
            info = candidate.stat()
            parts.extend([info.st_mtime_ns, info.st_size])
        except OSError:
            parts.extend([0, 0])
    return tuple(parts)


def get_db_connection() -> sqlite3.Connection:
    """
    Creates and configures a SQLite connection.
    Enables WAL mode and foreign key enforcement.
    """
    conn = sqlite3.connect(str(active_db_path()), timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    return conn


@contextmanager
def db_session() -> Generator[sqlite3.Connection, None, None]:
    """
    Context manager for database transactions.
    Automatically commits on normal exit and rolls back on unhandled exceptions.
    Ensures the connection is always cleanly closed.

    Usage:
        with db_session() as conn:
            conn.execute("INSERT INTO tasks ...", (...))
    """
    conn = get_db_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
