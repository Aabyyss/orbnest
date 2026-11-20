"""
Diagnostics
A small append-only log plus a health snapshot.

Several places in the app used to swallow exceptions with ``except: pass``,
which hid real failures (a crashing dashboard, a broken briefing) from both the
user and the developer. This module gives those failures somewhere to go and
gives the account drawer a place to show them.
"""

from __future__ import annotations

import os
import traceback
from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, List

from config.settings import BASE_DIR

MAX_LOG_BYTES = 512 * 1024
_LOG_NAME = "orbnest.log"


def _log_dir() -> Path:
    override = os.getenv("COMMAND_CENTER_LOG_DIR")
    path = Path(override) if override else BASE_DIR / "data" / "logs"
    try:
        path.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass
    return path


def log_path() -> Path:
    return _log_dir() / _LOG_NAME


def _rotate(path: Path) -> None:
    """Keeps one previous file so the log cannot grow without bound."""
    try:
        if path.exists() and path.stat().st_size > MAX_LOG_BYTES:
            path.replace(path.with_name(_LOG_NAME + ".1"))
    except OSError:
        pass


def log_event(level: str, message: str, exc: BaseException | None = None) -> None:
    """Writes one line. Logging must never be the reason something fails."""
    detail = ""
    if exc is not None:
        detail = " | " + "".join(
            traceback.format_exception_only(type(exc), exc)
        ).strip().replace("\n", " ")
    line = (
        f"{datetime.now().isoformat(timespec='seconds')} | {level.upper():5s} | "
        f"{(message or '').strip()}{detail}\n"
    )
    try:
        path = log_path()
        _rotate(path)
        with path.open("a", encoding="utf-8") as handle:
            handle.write(line)
    except OSError:
        pass


def log_exception(context: str, exc: BaseException) -> None:
    log_event("ERROR", context, exc)


def log_info(context: str) -> None:
    log_event("INFO", context)


def recent_events(limit: int = 12) -> List[str]:
    """Newest first, for display."""
    try:
        path = log_path()
        if not path.exists():
            return []
        with path.open("r", encoding="utf-8", errors="replace") as handle:
            lines = handle.readlines()
    except OSError:
        return []
    return [line.rstrip("\n") for line in lines[-limit:]][::-1]


def error_count_today() -> int:
    today = date.today().isoformat()
    return sum(
        1 for line in recent_events(limit=400) if line.startswith(today) and "| ERROR |" in line
    )


def _safe_count(conn, sql: str) -> int:
    try:
        row = conn.execute(sql).fetchone()
        return int(row[0] or 0)
    except Exception:
        return 0


def health_snapshot() -> Dict[str, Any]:
    """Everything needed to see the app's state, or to attach to a bug report."""
    from database.connection import db_session
    from database.migrations import current_version, LATEST_VERSION

    snapshot: Dict[str, Any] = {
        "schema_version": None,
        "schema_latest": LATEST_VERSION,
        "db_name": None,
        "db_size_kb": 0,
        "counts": {},
        "last_backup": None,
        "provider": os.getenv("AI_PROVIDER", "Built-in Offline Intelligence"),
        "errors_today": error_count_today(),
        "log_file": str(log_path()),
    }

    try:
        from database.connection import active_db_path

        path = active_db_path()
        snapshot["db_name"] = path.name
        if path.exists():
            snapshot["db_size_kb"] = round(path.stat().st_size / 1024, 1)
    except Exception as exc:
        log_exception("health: database path", exc)

    try:
        with db_session() as conn:
            snapshot["schema_version"] = current_version(conn)
            snapshot["counts"] = {
                "tasks": _safe_count(conn, "SELECT COUNT(*) FROM tasks"),
                "expenses": _safe_count(conn, "SELECT COUNT(*) FROM expenses"),
                "habits": _safe_count(conn, "SELECT COUNT(*) FROM habits"),
                "notes": _safe_count(conn, "SELECT COUNT(*) FROM notes"),
                "documents": _safe_count(conn, "SELECT COUNT(*) FROM documents"),
                "sessions": _safe_count(conn, "SELECT COUNT(*) FROM study_sessions"),
            }
    except Exception as exc:
        log_exception("health: database counts", exc)

    try:
        from services.preferences import get_setting

        snapshot["last_backup"] = get_setting("last_backup_at")
    except Exception:
        pass

    return snapshot
