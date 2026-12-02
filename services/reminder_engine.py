"""
Reminder engine for the desktop tray agent.

The Streamlit app checks whether a reminder is due on every rerun, which only
works while a tab is open. This module answers the same question for a headless
process: *for one account, what should the user be told right now?*

It deliberately avoids Streamlit imports so ``tools/tray_agent.py`` can run on
its own, and every function takes an explicit database path and ``now`` so tests
can drive it without touching a real account or sleeping.

Two kinds of reminder come out of here:

* **hydration** — reuses ``hydration_service.pop_due_reminder`` so the tray and
  the open tab share one schedule; whoever fires first advances it for both.
* **task digest** — once per day (after a configurable hour) a single summary of
  overdue and due-today tasks, so closing the browser does not mean missing a
  deadline.

Both respect the account's quiet hours, which live with the hydration options
because that is where the user sets them.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import database.auth as auth
from database.connection import db_session, set_active_db
from services import hydration_service as hydration
from services.preferences import get_setting, set_setting

KEY_TASK_DIGEST = "tray_task_digest_date"
KEY_DIGEST_HOUR = "tray_digest_hour"
DEFAULT_DIGEST_HOUR = 8

LEVEL_ORDER = {"danger": 0, "warning": 1, "info": 2, "success": 3}


# --------------------------------------------------------------------------- #
# Accounts
# --------------------------------------------------------------------------- #

def list_accounts(users_dir: Optional[Path] = None) -> List[Dict[str, str]]:
    """
    Every account that has a database on disk, with a friendly label.

    The auth database knows the display names; a database it does not mention
    (restored by hand, say) is still picked up by filename so its reminders keep
    working.
    """
    directory = Path(users_dir or auth.USERS_DIR)
    accounts: List[Dict[str, str]] = []
    seen = set()

    auth_db = Path(auth.AUTH_DB_PATH)
    if auth_db.exists():
        try:
            conn = sqlite3.connect(f"file:{auth_db}?mode=ro", uri=True)
            try:
                rows = conn.execute(
                    "SELECT username, display_name FROM users ORDER BY username"
                ).fetchall()
            finally:
                conn.close()
        except sqlite3.Error:
            rows = []
        for username, display_name in rows:
            path = auth.user_db_path(username)
            if not path.exists() or path in seen:
                continue
            seen.add(path)
            accounts.append(
                {
                    "username": username,
                    "label": (display_name or username).strip() or username,
                    "path": str(path),
                }
            )

    if directory.exists():
        for path in sorted(directory.glob("*.db")):
            if path in seen:
                continue
            seen.add(path)
            accounts.append({"username": path.stem, "label": path.stem, "path": str(path)})

    return accounts


# --------------------------------------------------------------------------- #
# Inspection helpers
# --------------------------------------------------------------------------- #

def _table_exists(conn: sqlite3.Connection, table: str) -> bool:
    return (
        conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (table,)
        ).fetchone()
        is not None
    )


def _task_tables_ready(conn: sqlite3.Connection) -> bool:
    return _table_exists(conn, "tasks")


def _archived_column(conn: sqlite3.Connection) -> bool:
    return any(row[1] == "archived_at" for row in conn.execute("PRAGMA table_info(tasks)"))


def _open_task_counts(today: str) -> Dict[str, List[str]]:
    """Titles of overdue and due-today tasks in the active database."""
    with db_session() as conn:
        if not _task_tables_ready(conn):
            return {"overdue": [], "today": []}
        archived = "AND archived_at IS NULL" if _archived_column(conn) else ""
        rows = conn.execute(
            f"""
            SELECT title, due_date FROM tasks
            WHERE status != 'Completed' AND due_date <= ? {archived}
            ORDER BY due_date, priority DESC
            """,
            (today,),
        ).fetchall()
    overdue = [row["title"] for row in rows if str(row["due_date"]) < today]
    due_today = [row["title"] for row in rows if str(row["due_date"]) == today]
    return {"overdue": overdue, "today": due_today}


def _digest_hour() -> int:
    raw = get_setting(KEY_DIGEST_HOUR, str(DEFAULT_DIGEST_HOUR))
    try:
        hour = int(str(raw).strip())
    except (TypeError, ValueError):
        return DEFAULT_DIGEST_HOUR
    return hour if 0 <= hour <= 23 else DEFAULT_DIGEST_HOUR


def get_digest_hour() -> int:
    """The hour of day (0-23) after which the task digest may fire."""
    return _digest_hour()


def set_digest_hour(hour: int) -> int:
    """The hour of day (0-23) after which the task digest may fire."""
    hour = int(hour)
    if not 0 <= hour <= 23:
        raise ValueError("Digest hour must be between 0 and 23.")
    set_setting(KEY_DIGEST_HOUR, str(hour))
    return hour


# --------------------------------------------------------------------------- #
# Collection
# --------------------------------------------------------------------------- #

def _quiet_now(now: datetime) -> bool:
    settings = hydration.get_settings()
    return settings["quiet_hours"] and hydration.in_quiet_hours(
        now, settings["quiet_start"], settings["quiet_end"]
    )


def collect_reminders(
    db_path: str | Path,
    label: str = "",
    now: Optional[datetime] = None,
    digest_hour: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """
    Reminders worth showing for one account right now (possibly none).

    Safe on a database that predates the hydration migration: it simply
    produces no hydration reminder until the app opens that account once.
    """
    now = now or datetime.now()
    path = Path(db_path)
    if not path.exists():
        return []

    set_active_db(path)
    reminders: List[Dict[str, Any]] = []

    if _quiet_now(now):
        return reminders

    hydration_ready = True
    try:
        conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        try:
            hydration_ready = _table_exists(conn, "hydration_logs")
        finally:
            conn.close()
    except sqlite3.Error:
        hydration_ready = False

    if hydration_ready:
        try:
            water = hydration.pop_due_reminder(now)
        except Exception:
            water = None
        if water:
            reminders.append(
                {
                    "kind": "hydration",
                    "level": "info",
                    "icon": "💧",
                    "title": "Time for water",
                    "message": water["message"],
                    "view": "Today",
                    "account": label,
                    "key": f"hydration:{path}:{water['next_at'].isoformat()}",
                }
            )

    hour = _digest_hour() if digest_hour is None else int(digest_hour)
    today = now.date().isoformat()
    already_sent = (get_setting(KEY_TASK_DIGEST, "") or "").strip() == today
    if now.hour >= hour and not already_sent:
        counts = _open_task_counts(today)
        overdue, due_today = counts["overdue"], counts["today"]
        if overdue or due_today:
            parts = []
            if overdue:
                shown = ", ".join(f"'{title}'" for title in overdue[:3])
                parts.append(f"{len(overdue)} overdue ({shown})")
            if due_today:
                shown = ", ".join(f"'{title}'" for title in due_today[:3])
                parts.append(f"{len(due_today)} due today ({shown})")
            reminders.append(
                {
                    "kind": "tasks",
                    "level": "danger" if overdue else "warning",
                    "icon": "⚠️" if overdue else "⏰",
                    "title": "Task check-in",
                    "message": " · ".join(parts),
                    "view": "Tasks",
                    "account": label,
                    "key": f"tasks:{path}:{today}",
                }
            )
        try:
            set_setting(KEY_TASK_DIGEST, today)
        except Exception:
            # A database without app_settings has nothing to remember, and
            # firing the digest again next minute would be worse than silence.
            pass

    reminders.sort(key=lambda item: LEVEL_ORDER.get(item["level"], 9))
    return reminders


def collect_all(
    accounts: Optional[List[Dict[str, str]]] = None,
    now: Optional[datetime] = None,
) -> List[Dict[str, Any]]:
    """Reminders for every account, in one pass."""
    accounts = accounts if accounts is not None else list_accounts()
    now = now or datetime.now()
    collected: List[Dict[str, Any]] = []
    for account in accounts:
        collected.extend(
            collect_reminders(account["path"], account.get("label") or account["username"], now)
        )
    return collected
