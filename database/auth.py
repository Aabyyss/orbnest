"""
Local multiuser authentication.

Accounts live in one shared ``data/auth.db``. Every account owns a private
SQLite database at ``data/users/<username>-<hash>.db``, so each person's tasks,
expenses, habits and study history are fully separated without adding user
columns to every table.

Passwords are stored as PBKDF2-SHA256 hashes with a per-user salt. Sign-in
tokens are random 32-byte values kept in ``data/auth.db`` so a browser
(including a phone on the same network) stays signed in across reloads.
"""

import hashlib
import re
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Generator

from config.settings import AUTH_DB_PATH, DB_PATH, USERS_DIR
PBKDF2_ITERATIONS = 200_000
MIN_PASSWORD_LENGTH = 6
SESSION_DAYS = 7
USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ._-]{1,31}$")


@contextmanager
def _auth_session() -> Generator[sqlite3.Connection, None, None]:
    """One short-lived connection to the shared account database."""
    USERS_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(AUTH_DB_PATH), timeout=30.0)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_auth_db() -> None:
    """Creates the account tables if they do not exist yet."""
    with _auth_session() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                display_name TEXT NOT NULL DEFAULT '',
                salt TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL,
                last_login TEXT
            );

            CREATE TABLE IF NOT EXISTS sessions (
                token TEXT PRIMARY KEY,
                username TEXT NOT NULL,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS app_meta (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            """
        )


def user_db_path(username: str) -> Path:
    """Stable private database path for one account."""
    slug = re.sub(r"[^a-z0-9_-]+", "-", (username or "").strip().lower()).strip("-") or "user"
    digest = hashlib.sha1((username or "").strip().lower().encode("utf-8")).hexdigest()[:8]
    return USERS_DIR / f"{slug}-{digest}.db"


def _hash_password(password: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), PBKDF2_ITERATIONS
    ).hex()


def _validate_username(username: str) -> str:
    cleaned = (username or "").strip()
    if not USERNAME_PATTERN.match(cleaned):
        raise ValueError(
            "Username must be 2-32 characters: letters, numbers, spaces, dots, dashes or underscores."
        )
    return cleaned


def count_users() -> int:
    init_auth_db()
    with _auth_session() as conn:
        return int(conn.execute("SELECT COUNT(*) FROM users").fetchone()[0])


def list_users() -> list[dict[str, Any]]:
    """Existing accounts, for the sign-in helper text."""
    init_auth_db()
    with _auth_session() as conn:
        rows = conn.execute(
            "SELECT username, display_name, created_at, last_login FROM users ORDER BY username"
        ).fetchall()
    return [dict(row) for row in rows]


def create_user(username: str, password: str, display_name: str = "") -> dict[str, Any]:
    """Registers an account. Raises ValueError with a user-facing message."""
    cleaned = _validate_username(username)
    if len(password or "") < MIN_PASSWORD_LENGTH:
        raise ValueError(f"Password must be at least {MIN_PASSWORD_LENGTH} characters.")

    salt = secrets.token_hex(16)
    now = datetime.now().isoformat()
    try:
        with _auth_session() as conn:
            conn.execute(
                "INSERT INTO users (username, display_name, salt, password_hash, created_at, last_login) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (cleaned, (display_name or "").strip() or cleaned, salt, _hash_password(password, salt), now, now),
            )
    except sqlite3.IntegrityError as exc:
        raise ValueError("That username is already taken.") from exc

    return get_user(cleaned) or {}


def get_user(username: str) -> dict[str, Any] | None:
    init_auth_db()
    with _auth_session() as conn:
        row = conn.execute(
            "SELECT username, display_name, created_at, last_login FROM users WHERE username = ?",
            ((username or "").strip(),),
        ).fetchone()
    return dict(row) if row else None


def verify_user(username: str, password: str) -> dict[str, Any] | None:
    """Returns the account when the password matches, otherwise None."""
    init_auth_db()
    with _auth_session() as conn:
        row = conn.execute(
            "SELECT username, display_name, salt, password_hash FROM users WHERE username = ?",
            ((username or "").strip(),),
        ).fetchone()
        if row is None:
            return None
        if not secrets.compare_digest(row["password_hash"], _hash_password(password or "", row["salt"])):
            return None
        conn.execute("UPDATE users SET last_login = ? WHERE username = ?", (datetime.now().isoformat(), row["username"]))
    return {"username": row["username"], "display_name": row["display_name"]}


def change_password(username: str, old_password: str, new_password: str) -> None:
    """Changes a password after checking the current one."""
    if verify_user(username, old_password) is None:
        raise ValueError("Current password is incorrect.")
    if len(new_password or "") < MIN_PASSWORD_LENGTH:
        raise ValueError(f"Password must be at least {MIN_PASSWORD_LENGTH} characters.")
    salt = secrets.token_hex(16)
    with _auth_session() as conn:
        conn.execute(
            "UPDATE users SET salt = ?, password_hash = ? WHERE username = ?",
            (salt, _hash_password(new_password, salt), username.strip()),
        )


# --------------------------------------------------------------------------- #
# Persistent sign-in tokens (survive reloads and work on any device)
# --------------------------------------------------------------------------- #

def create_session(username: str) -> str:
    """Issues a random token that keeps this browser signed in."""
    token = secrets.token_urlsafe(32)
    now = datetime.now()
    with _auth_session() as conn:
        # Drop expired tokens so the table does not grow forever
        conn.execute("DELETE FROM sessions WHERE expires_at < ?", (now.isoformat(),))
        conn.execute(
            "INSERT INTO sessions (token, username, created_at, expires_at) VALUES (?, ?, ?, ?)",
            (token, username, now.isoformat(), (now + timedelta(days=SESSION_DAYS)).isoformat()),
        )
    return token


def resolve_session(token: str | None) -> dict[str, Any] | None:
    """Returns the account for a valid, unexpired token."""
    if not token:
        return None
    init_auth_db()
    with _auth_session() as conn:
        row = conn.execute(
            "SELECT s.username, s.expires_at, u.display_name FROM sessions s "
            "JOIN users u ON u.username = s.username WHERE s.token = ?",
            (token,),
        ).fetchone()
        if row is None:
            return None
        if row["expires_at"] < datetime.now().isoformat():
            conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
            return None
    return {"username": row["username"], "display_name": row["display_name"]}


def delete_session(token: str | None) -> None:
    """Signs a browser out."""
    if not token:
        return
    init_auth_db()
    with _auth_session() as conn:
        conn.execute("DELETE FROM sessions WHERE token = ?", (token,))


# --------------------------------------------------------------------------- #
# First-run data adoption
# --------------------------------------------------------------------------- #

def adopt_legacy_data(username: str) -> bool:
    """
    Gives the very first account the existing single-user database, so all of
    the data created before accounts existed is not stranded. Runs at most once.
    """
    dest = user_db_path(username)
    if dest.exists():
        return False

    with _auth_session() as conn:
        claimed = conn.execute("SELECT value FROM app_meta WHERE key = 'legacy_claimed'").fetchone()
        if claimed is not None:
            return False

    if not DB_PATH.exists():
        return False

    dest.parent.mkdir(parents=True, exist_ok=True)
    source = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    target = sqlite3.connect(str(dest))
    try:
        source.backup(target)  # WAL-safe copy of the whole history
    finally:
        target.close()
        source.close()

    with _auth_session() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO app_meta (key, value) VALUES ('legacy_claimed', ?)", (username,)
        )
    return True
