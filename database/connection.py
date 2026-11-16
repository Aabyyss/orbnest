"""
Database Connection Manager
Provides thread-safe SQLite connection handling with context managers,
enabling foreign keys, WAL mode, and dict-like row factories.
"""

import sqlite3
from contextlib import contextmanager
from typing import Generator
from config.settings import DB_PATH


def get_db_connection() -> sqlite3.Connection:
    """
    Creates and configures a SQLite connection.
    Enables WAL mode and foreign key enforcement.
    """
    conn = sqlite3.connect(str(DB_PATH), timeout=30.0)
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
