"""
Hydration reminders and water logging.

Two pieces of state: a water log (one row per drink, per day) and a handful of
preferences in ``app_settings`` — interval, glass size, daily goal and quiet
hours. Reminders are deliberately *not* a background daemon: the app checks
whether the next reminder is due whenever it runs, and a fragment re-checks
every minute while a tab is open. That keeps the cadence (every two hours by
default) working without a process, the same way recurring commitments do.

``due_date``-style imports are avoided on purpose: every function takes an
optional ``now`` so tests can move the clock without sleeping.
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from typing import Any, Dict, List, Optional

from database.connection import db_session
from services.preferences import get_setting, set_setting

# --------------------------------------------------------------------------- #
# Options
# --------------------------------------------------------------------------- #

KEY_ENABLED = "hydration_enabled"
KEY_INTERVAL = "hydration_interval_minutes"
KEY_GOAL = "hydration_goal_ml"
KEY_GLASS = "hydration_glass_ml"
KEY_QUIET = "hydration_quiet_hours"
KEY_QUIET_START = "hydration_quiet_start"
KEY_QUIET_END = "hydration_quiet_end"
KEY_NEXT = "hydration_next_reminder"
KEY_FREEZES = "hydration_freeze_dates"

#: One missed day can be forgiven per week, so a single off day does not wipe
#: a long streak. Frozen dates are stored in ``app_settings`` as ISO dates.
FREEZE_WINDOW_DAYS = 7

DEFAULT_INTERVAL_MINUTES = 120  # every two hours
DEFAULT_GOAL_ML = 2000
DEFAULT_GLASS_ML = 250
DEFAULT_QUIET_HOURS = True
DEFAULT_QUIET_START = 22  # 10pm
DEFAULT_QUIET_END = 7  # 7am

MIN_INTERVAL_MINUTES = 15
MAX_INTERVAL_MINUTES = 480
MIN_GOAL_ML = 500
MAX_GOAL_ML = 6000
MIN_GLASS_ML = 50
MAX_GLASS_ML = 1000
MAX_LOG_ML = 2000

#: Presets shown in the UI (minutes -> label).
INTERVAL_CHOICES = {
    30: "Every 30 minutes",
    60: "Every hour",
    90: "Every 90 minutes",
    120: "Every 2 hours",
    180: "Every 3 hours",
    240: "Every 4 hours",
}
GLASS_CHOICES = [200, 250, 300, 400, 500]
GOAL_CHOICES = [1500, 2000, 2500, 3000]
SNOOZE_CHOICES = [15, 30, 60]


# --------------------------------------------------------------------------- #
# Settings
# --------------------------------------------------------------------------- #

def _as_int(key: str, default: int, low: int, high: int) -> int:
    raw = get_setting(key, str(default))
    try:
        value = int(str(raw).strip())
    except (TypeError, ValueError):
        return default
    return value if low <= value <= high else default


def _as_bool(key: str, default: bool) -> bool:
    raw = get_setting(key, "1" if default else "0")
    return str(raw).strip().lower() not in ("0", "false", "no", "off", "")


def _parse_datetime(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value))
    except (TypeError, ValueError):
        return None


def get_settings() -> Dict[str, Any]:
    """Every hydration preference, with defaults filled in and ranges enforced."""
    return {
        "enabled": _as_bool(KEY_ENABLED, True),
        "interval_minutes": _as_int(KEY_INTERVAL, DEFAULT_INTERVAL_MINUTES, MIN_INTERVAL_MINUTES, MAX_INTERVAL_MINUTES),
        "goal_ml": _as_int(KEY_GOAL, DEFAULT_GOAL_ML, MIN_GOAL_ML, MAX_GOAL_ML),
        "glass_ml": _as_int(KEY_GLASS, DEFAULT_GLASS_ML, MIN_GLASS_ML, MAX_GLASS_ML),
        "quiet_hours": _as_bool(KEY_QUIET, DEFAULT_QUIET_HOURS),
        "quiet_start": _as_int(KEY_QUIET_START, DEFAULT_QUIET_START, 0, 23),
        "quiet_end": _as_int(KEY_QUIET_END, DEFAULT_QUIET_END, 0, 23),
        "next_reminder": _parse_datetime(get_setting(KEY_NEXT, None)),
    }


def update_settings(
    *,
    enabled: Optional[bool] = None,
    interval_minutes: Optional[int] = None,
    goal_ml: Optional[int] = None,
    glass_ml: Optional[int] = None,
    quiet_hours: Optional[bool] = None,
    quiet_start: Optional[int] = None,
    quiet_end: Optional[int] = None,
    now: Optional[datetime] = None,
) -> Dict[str, Any]:
    """
    Saves whichever options were supplied and returns the fresh settings.

    Changing the interval (or switching reminders back on) restarts the clock
    from now, so a shorter interval takes effect immediately instead of after
    the old, longer wait.
    """
    now = now or datetime.now()

    if interval_minutes is not None:
        interval_minutes = int(interval_minutes)
        if not MIN_INTERVAL_MINUTES <= interval_minutes <= MAX_INTERVAL_MINUTES:
            raise ValueError(
                f"Reminder interval must be between {MIN_INTERVAL_MINUTES} and "
                f"{MAX_INTERVAL_MINUTES} minutes."
            )
    if goal_ml is not None:
        goal_ml = int(goal_ml)
        if not MIN_GOAL_ML <= goal_ml <= MAX_GOAL_ML:
            raise ValueError(f"Daily goal must be between {MIN_GOAL_ML} and {MAX_GOAL_ML} ml.")
    if glass_ml is not None:
        glass_ml = int(glass_ml)
        if not MIN_GLASS_ML <= glass_ml <= MAX_GLASS_ML:
            raise ValueError(f"Glass size must be between {MIN_GLASS_ML} and {MAX_GLASS_ML} ml.")
    for hour in (quiet_start, quiet_end):
        if hour is not None and not 0 <= int(hour) <= 23:
            raise ValueError("Quiet hours must be an hour between 0 and 23.")

    writes = (
        (KEY_ENABLED, enabled, lambda v: "1" if v else "0"),
        (KEY_INTERVAL, interval_minutes, str),
        (KEY_GOAL, goal_ml, str),
        (KEY_GLASS, glass_ml, str),
        (KEY_QUIET, quiet_hours, lambda v: "1" if v else "0"),
        (KEY_QUIET_START, quiet_start, str),
        (KEY_QUIET_END, quiet_end, str),
    )
    for key, value, encode in writes:
        if value is not None:
            set_setting(key, encode(value))

    if enabled is not None or interval_minutes is not None:
        settings = get_settings()
        if settings["enabled"]:
            _schedule_next(now, settings)
        else:
            set_setting(KEY_NEXT, "")

    return get_settings()


# --------------------------------------------------------------------------- #
# Scheduling
# --------------------------------------------------------------------------- #

def _schedule_next(when: datetime, settings: Optional[Dict[str, Any]] = None, minutes: Optional[int] = None) -> datetime:
    settings = settings or get_settings()
    gap = settings["interval_minutes"] if minutes is None else int(minutes)
    next_at = when + timedelta(minutes=gap)
    set_setting(KEY_NEXT, next_at.isoformat(timespec="seconds"))
    return next_at


def in_quiet_hours(now: Optional[datetime] = None, start: int = DEFAULT_QUIET_START, end: int = DEFAULT_QUIET_END) -> bool:
    """True during the overnight window (a window may wrap past midnight)."""
    hour = (now or datetime.now()).hour
    if start == end:
        return False
    if start < end:
        return start <= hour < end
    return hour >= start or hour < end


def snooze(minutes: int = 30, now: Optional[datetime] = None) -> datetime:
    """Pushes the next reminder back without logging a drink."""
    now = now or datetime.now()
    minutes = int(minutes)
    if not 5 <= minutes <= 240:
        raise ValueError("Snooze must be between 5 and 240 minutes.")
    return _schedule_next(now, minutes=minutes)


def remind_now(now: Optional[datetime] = None) -> None:
    """Makes the next due-check fire straight away (used by the test button)."""
    now = now or datetime.now()
    set_setting(KEY_NEXT, (now - timedelta(seconds=1)).isoformat(timespec="seconds"))


def skip_today(now: Optional[datetime] = None) -> datetime:
    """Silences reminders for the rest of the day without pausing them."""
    now = now or datetime.now()
    settings = get_settings()
    wake_hour = settings["quiet_end"] if settings["quiet_hours"] else 8
    tomorrow = now.date() + timedelta(days=1)
    until = datetime.combine(tomorrow, time(hour=max(0, min(23, wake_hour))))
    if until <= now:
        until = now + timedelta(hours=1)
    set_setting(KEY_NEXT, until.isoformat(timespec="seconds"))
    return until


def next_reminder_label(now: Optional[datetime] = None) -> str:
    """Human wording for the next reminder, e.g. ``in 1h 05m``."""
    now = now or datetime.now()
    settings = get_settings()
    if not settings["enabled"]:
        return "Paused"
    next_at = settings["next_reminder"]
    if next_at is None:
        return "Not scheduled"
    remaining = next_at - now
    total_minutes = int(remaining.total_seconds() // 60)
    if total_minutes <= 0:
        return "Now"
    hours, minutes = divmod(total_minutes, 60)
    if hours:
        return f"in {hours}h {minutes:02d}m"
    return f"in {minutes}m"


# --------------------------------------------------------------------------- #
# Water log
# --------------------------------------------------------------------------- #

def log_water(amount_ml: Optional[int] = None, now: Optional[datetime] = None) -> Dict[str, Any]:
    """Records a drink and restarts the reminder clock."""
    now = now or datetime.now()
    settings = get_settings()
    amount = int(amount_ml if amount_ml is not None else settings["glass_ml"])
    if not MIN_GLASS_ML <= amount <= MAX_LOG_ML:
        raise ValueError(f"A drink must be between {MIN_GLASS_ML} and {MAX_LOG_ML} ml.")

    with db_session() as conn:
        conn.execute(
            "INSERT INTO hydration_logs (amount_ml, logged_at, date) VALUES (?, ?, ?)",
            (amount, now.isoformat(timespec="seconds"), now.date().isoformat()),
        )
    if settings["enabled"]:
        _schedule_next(now, settings)
    # The drink belongs to the day it was logged on, which is not necessarily
    # today when the caller supplies its own clock (tests, backfill).
    return progress(day=now.date(), now=now)


def today_entries(day: Optional[date] = None) -> List[Dict[str, Any]]:
    day = day or date.today()
    with db_session() as conn:
        rows = conn.execute(
            "SELECT id, amount_ml, logged_at FROM hydration_logs WHERE date = ? ORDER BY logged_at, id",
            (day.isoformat(),),
        ).fetchall()
    return [
        {
            "id": row["id"],
            "amount_ml": row["amount_ml"],
            "logged_at": row["logged_at"],
            "time": str(row["logged_at"])[11:16],
        }
        for row in rows
    ]


def total_ml(day: Optional[date] = None) -> int:
    day = day or date.today()
    with db_session() as conn:
        row = conn.execute(
            "SELECT COALESCE(SUM(amount_ml), 0) FROM hydration_logs WHERE date = ?",
            (day.isoformat(),),
        ).fetchone()
    return int(row[0] or 0)


def undo_last_log(day: Optional[date] = None) -> bool:
    """Removes the most recent drink today (a misclick does not skew the day)."""
    day = day or date.today()
    with db_session() as conn:
        row = conn.execute(
            "SELECT id FROM hydration_logs WHERE date = ? ORDER BY logged_at DESC, id DESC LIMIT 1",
            (day.isoformat(),),
        ).fetchone()
        if row is None:
            return False
        conn.execute("DELETE FROM hydration_logs WHERE id = ?", (row["id"],))
    return True


def reset_day(day: Optional[date] = None) -> int:
    """Clears today's log and returns how many entries were removed."""
    day = day or date.today()
    with db_session() as conn:
        cursor = conn.execute("DELETE FROM hydration_logs WHERE date = ?", (day.isoformat(),))
        return int(cursor.rowcount or 0)


def daily_history(days: int = 7, today: Optional[date] = None) -> List[Dict[str, Any]]:
    """One row per day for the last ``days`` days, oldest first."""
    today = today or date.today()
    start = today - timedelta(days=max(days, 1) - 1)
    with db_session() as conn:
        rows = conn.execute(
            "SELECT date, COALESCE(SUM(amount_ml), 0) FROM hydration_logs "
            "WHERE date BETWEEN ? AND ? GROUP BY date",
            (start.isoformat(), today.isoformat()),
        ).fetchall()
    totals = {str(row[0]): int(row[1] or 0) for row in rows}
    goal = get_settings()["goal_ml"]
    history = []
    for offset in range(max(days, 1)):
        day = start + timedelta(days=offset)
        amount = totals.get(day.isoformat(), 0)
        history.append(
            {
                "date": day.isoformat(),
                "label": day.strftime("%a"),
                "total_ml": amount,
                "met": goal > 0 and amount >= goal,
            }
        )
    return history


def freeze_dates() -> List[date]:
    raw = get_setting(KEY_FREEZES, "") or ""
    dates = []
    for piece in str(raw).split(","):
        piece = piece.strip()
        if not piece:
            continue
        try:
            dates.append(date.fromisoformat(piece))
        except ValueError:
            continue
    return sorted(dates)


def can_use_freeze(day: Optional[date] = None) -> bool:
    """True when yesterday missed the goal and no grace day was used this week."""
    day = day or date.today()
    goal = get_settings()["goal_ml"]
    if goal <= 0:
        return False
    yesterday = day - timedelta(days=1)
    if total_ml(yesterday) >= goal:
        return False
    freezes = freeze_dates()
    if yesterday in freezes:
        return False
    window_start = day - timedelta(days=FREEZE_WINDOW_DAYS)
    return not any(window_start <= frozen <= day for frozen in freezes)


def use_streak_freeze(day: Optional[date] = None) -> bool:
    """Forgets one missed day so the goal streak survives it."""
    day = day or date.today()
    if not can_use_freeze(day):
        return False
    freezes = freeze_dates() + [day - timedelta(days=1)]
    set_setting(KEY_FREEZES, ",".join(item.isoformat() for item in sorted(set(freezes))))
    return True


def goal_streak(day: Optional[date] = None, lookback_days: int = 400) -> int:
    """
    Consecutive days that hit the goal.

    Today is allowed to still be in progress: the streak then counts back from
    yesterday instead of dropping to zero every morning.
    """
    day = day or date.today()
    goal = get_settings()["goal_ml"]
    if goal <= 0:
        return 0
    start = day - timedelta(days=lookback_days)
    with db_session() as conn:
        rows = conn.execute(
            "SELECT date, COALESCE(SUM(amount_ml), 0) FROM hydration_logs "
            "WHERE date BETWEEN ? AND ? GROUP BY date",
            (start.isoformat(), day.isoformat()),
        ).fetchall()
    totals = {str(row[0]): int(row[1] or 0) for row in rows}
    frozen = {item.isoformat() for item in freeze_dates()}

    def met(candidate: date) -> bool:
        return totals.get(candidate.isoformat(), 0) >= goal or candidate.isoformat() in frozen

    cursor = day
    if not met(cursor):
        cursor = day - timedelta(days=1)
    streak = 0
    while cursor >= start and met(cursor):
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def progress(day: Optional[date] = None, now: Optional[datetime] = None) -> Dict[str, Any]:
    """Everything a hydration card needs, in one read."""
    now = now or datetime.now()
    # The card always describes the day the caller is asking about, so a
    # supplied clock (tests, late-night use) never reads the wrong log.
    day = day or now.date()
    settings = get_settings()
    entries = today_entries(day)
    consumed = sum(entry["amount_ml"] for entry in entries)
    goal = settings["goal_ml"]
    glass = settings["glass_ml"]
    next_at = settings["next_reminder"]
    quiet = settings["quiet_hours"] and in_quiet_hours(
        now, settings["quiet_start"], settings["quiet_end"]
    )
    return {
        "total_ml": consumed,
        "goal_ml": goal,
        "remaining_ml": max(goal - consumed, 0),
        "percent": min(int(round(consumed / goal * 100)), 100) if goal else 0,
        "goal_met": goal > 0 and consumed >= goal,
        "glasses": consumed // glass if glass else 0,
        "entries": entries,
        "streak": goal_streak(day),
        "can_freeze": can_use_freeze(day),
        "freezes_used": len(freeze_dates()),
        "history": daily_history(7, day),
        "settings": settings,
        "next_at": next_at,
        "due": bool(settings["enabled"] and next_at is not None and next_at <= now),
        "quiet_now": quiet,
        "now": now,
    }


# --------------------------------------------------------------------------- #
# Notifications
# --------------------------------------------------------------------------- #

def pop_due_reminder(now: Optional[datetime] = None) -> Optional[Dict[str, Any]]:
    """
    Returns a reminder when one is due, and moves the schedule forward.

    Called after every rerun (and every minute while a tab is open), so the
    reminder fires once per interval rather than on every interaction.
    """
    now = now or datetime.now()
    settings = get_settings()
    if not settings["enabled"]:
        return None
    if settings["quiet_hours"] and in_quiet_hours(now, settings["quiet_start"], settings["quiet_end"]):
        return None
    next_at = settings["next_reminder"]
    if next_at is None:
        _schedule_next(now, settings)
        return None
    if next_at > now:
        return None

    state = progress(day=now.date(), now=now)
    next_at = _schedule_next(now, settings)
    return {
        "message": f"Time for water — {state['total_ml']} of {state['goal_ml']} ml today "
        f"({state['remaining_ml']} ml to go).",
        "amount_ml": settings["glass_ml"],
        "total_ml": state["total_ml"],
        "goal_ml": settings["goal_ml"],
        "next_at": next_at,
    }


def notification(now: Optional[datetime] = None) -> Optional[Dict[str, Any]]:
    """The dashboard/notification-engine entry for hydration, if there is one."""
    now = now or datetime.now()
    state = progress(now=now)
    settings = state["settings"]
    if not settings["enabled"]:
        return None
    if state["goal_met"]:
        return {
            "level": "success",
            "icon": "💧",
            "title": "Hydration goal reached",
            "message": (
                f"{state['total_ml']} of {state['goal_ml']} ml today — "
                f"{state['streak']} day streak. Keep it going."
            ),
            "category": "Health",
            "view": "Today",
        }
    if state["due"] and not state["quiet_now"]:
        return {
            "level": "info",
            "icon": "💧",
            "title": "Time to hydrate",
            "message": (
                f"{state['total_ml']} of {state['goal_ml']} ml today — "
                f"{state['remaining_ml']} ml to go. Reminders run every "
                f"{settings['interval_minutes']} minutes."
            ),
            "category": "Health",
            "view": "Today",
        }
    return None


def format_ml(amount: int) -> str:
    """``2000`` -> ``2.0 L``; smaller amounts stay in ml."""
    amount = int(amount)
    if amount >= 1000:
        return f"{amount / 1000:.1f} L"
    return f"{amount} ml"
