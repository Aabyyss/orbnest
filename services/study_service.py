"""
Study Time Tracker & Digital Partner Service
Manages study sessions, Pomodoro focus logs, partner state,
and study analytics with SQLite persistence.
"""

import csv
import io
import json
import math
from datetime import date, datetime, timedelta
from typing import Any
from database.connection import db_session
from config.settings import (
    DEFAULT_STUDY_DAILY_GOAL,
    STUDY_BOND_MINUTES_PER_LEVEL,
    STUDY_MAX_CUSTOM_PRESETS,
    STUDY_NEGLECTED_AFTER_DAYS,
    STUDY_BREAK_SESSION_TYPES,
    STUDY_FOCUS_SESSION_TYPES,
)

# Break sessions are stored for completeness but excluded from every focus metric
FOCUS_FILTER_SQL = "session_type NOT IN ('Short Break', 'Long Break')"
BREAK_FILTER_SQL = "session_type IN ('Short Break', 'Long Break')"
DAILY_GOAL_KEY = "daily_goal_minutes"
# How many trailing days define "your recent study rate" for forecasts
FORECAST_WINDOW_DAYS = 14


PARTNER_PROFILES: dict[str, dict[str, Any]] = {
    "Rabbit": {
        "name": "Bella the Focus Bunny",
        "species": "Rabbit",
        "emoji": "🐰",
        "accent": "#c1457f",
        "badge": "Agile Learner",
        "bio": "Energetic, bright, and always cheering for your micro-wins. Hops with joy on completed sessions!",
        "quotes": [
            "Hop to it! You've got this focused mindset today!",
            "Small daily hops lead to massive creative leaps!",
            "Deep focus mode engaged. Nibble down one problem at a time! 🥕",
            "I'm keeping watch while you conquer this study block!",
        ],
        "break_quotes": [
            "Time to stretch your bunny ears and drink some water! 💧",
            "Great hop! Rest your eyes for a moment.",
        ],
    },
    "Fox": {
        "name": "Rusty the Clever Fox",
        "species": "Fox",
        "emoji": "🦊",
        "accent": "#e67a1e",
        "badge": "Tactical Scholar",
        "bio": "Sharp, strategic, and deeply observant. Master of uninterrupted deep work and clever insights.",
        "quotes": [
            "Stay sharp and outsmart all distractions today.",
            "Strategy beats sheer volume. Focus deeply on the core concept.",
            "I'm right here beside you. Let's solve this puzzle together! 🦊",
            "Mastery is built through relentless, quiet focus.",
        ],
        "break_quotes": [
            "Take a tactical breather. Clear your mind for the next round.",
            "Step outside, breathe deeply, and reset your wits.",
        ],
    },
    "Koala": {
        "name": "Koko the Zen Koala",
        "species": "Koala",
        "emoji": "🐨",
        "accent": "#10b981",
        "badge": "Calm Anchor",
        "bio": "Serene, peaceful, and unshakeable. Helps lower study stress through mindful, relaxed pacing.",
        "quotes": [
            "Take a slow, deep breath. Learning is a peaceful marathon.",
            "No rush, no panic. Calm presence unlocks true understanding.",
            "Let thoughts settle like gentle leaves. We are making progress.",
            "Peaceful, steady momentum is unstoppable.",
        ],
        "break_quotes": [
            "Savor this gentle break. Let your shoulders relax completely 🍃",
            "Breathe in peace, exhale tension. You are doing wonderfully.",
        ],
    },
    "AI Robot": {
        "name": "Nova the AI Sentinel",
        "species": "AI Robot",
        "emoji": "🤖",
        "accent": "#38bdf8",
        "badge": "Quantum Co-Pilot",
        "bio": "Futuristic, ultra-efficient companion running neural focus subroutines and telemetry.",
        "quotes": [
            "Neural focus protocol initialized. Distraction shields at 100%.",
            "Synaptic pathways optimizing for high-density knowledge absorption.",
            "Target locked on core subject. Processing velocity: optimal! ⚡",
            "Co-pilot active. Executing uninterrupted productivity cycle.",
        ],
        "break_quotes": [
            "Thermal reset initiated. Recharging human cognitive batteries 🔋",
            "Buffer flush complete. Rest your visual sensors.",
        ],
    },
}


def normalize_partner_name(raw: str) -> str:
    """Normalizes raw partner names (e.g., 'Rabbit 🐰' -> 'Rabbit')."""
    raw = (raw or "").strip()
    if "Fox" in raw:
        return "Fox"
    if "Koala" in raw:
        return "Koala"
    if "Robot" in raw or "AI" in raw:
        return "AI Robot"
    return "Rabbit"


def get_partner_profile(partner_key: str, custom_name: str | None = None) -> dict[str, Any]:
    """Retrieves metadata and quotes for a given partner, applying custom name if available."""
    key = normalize_partner_name(partner_key)
    base = dict(PARTNER_PROFILES.get(key, PARTNER_PROFILES["Rabbit"]))
    name_to_use = (custom_name or "").strip()
    if not name_to_use:
        try:
            name_to_use = get_saved_partner_name()
        except Exception:
            name_to_use = "Nova"
    if name_to_use:
        base["name"] = name_to_use
    return base


def log_study_session(
    subject: str,
    duration_minutes: int,
    session_type: str = "Pomodoro",
    partner_type: str = "Rabbit",
    notes: str = "",
    date_str: str | None = None,
    task_id: int | None = None,
) -> int:
    """
    Logs a completed study or focus session into the database.

    ``task_id`` optionally names the task this focus block belonged to, so the
    task board can show how much real focus each commitment received.
    """
    cleaned_subject = (subject or "").strip() or "General Study"
    cleaned_duration = max(1, int(duration_minutes))
    cleaned_type = (session_type or "").strip() or "Pomodoro"
    normalized_partner = normalize_partner_name(partner_type)
    effective_date = date_str or date.today().isoformat()
    now_iso = datetime.now().isoformat()

    columns = [
        "subject",
        "duration_minutes",
        "session_type",
        "partner_type",
        "notes",
        "date",
        "created_at",
    ]
    values: list[Any] = [
        cleaned_subject,
        cleaned_duration,
        cleaned_type,
        normalized_partner,
        (notes or "").strip(),
        effective_date,
        now_iso,
    ]
    # Only reference task_id when it is used, so databases that have not
    # migrated yet keep logging sessions exactly as before.
    if task_id is not None:
        columns.append("task_id")
        values.append(int(task_id))

    with db_session() as conn:
        cursor = conn.cursor()
        placeholders = ", ".join("?" for _ in columns)
        cursor.execute(
            f"INSERT INTO study_sessions ({', '.join(columns)}) VALUES ({placeholders})",
            tuple(values),
        )
        new_session_id = cursor.lastrowid

    # Cross-Module Interconnection: Finishing a focus session updates habits & tasks!
    if cleaned_type not in ("Short Break", "Long Break"):
        try:
            # 1. Habit streak auto-count: search for relevant habits
            from services.habit_service import get_habits, toggle_habit_log
            all_habits = get_habits(active_only=True)
            subj_lower = cleaned_subject.lower()
            focus_keywords = ["study", "deep work", "focus", "learn", "reading", "read", "work", subj_lower]
            for h in all_habits:
                h_name_lower = h["name"].lower()
                if any(kw in h_name_lower for kw in focus_keywords) or subj_lower in h_name_lower:
                    toggle_habit_log(h["id"], effective_date, target_count=h["target_count"])
                    break

            # 2. Task completion: an explicitly linked task is completed; otherwise
            # keep the older behaviour of matching the subject against open titles.
            from services.task_service import get_all_tasks, mark_task_status
            if task_id is not None:
                mark_task_status(int(task_id), "Completed")
            else:
                pending_tasks = get_all_tasks(status="Pending")
                for t in pending_tasks:
                    t_title_lower = t["title"].lower()
                    if subj_lower in t_title_lower or (t["description"] and subj_lower in t["description"].lower()):
                        mark_task_status(t["id"], "Completed")
                        break
        except Exception:
            pass  # Silently ensure session logging never fails

    return new_session_id


def get_study_sessions(limit: int = 50, subject: str | None = None) -> list[dict[str, Any]]:
    """Retrieves recent study sessions, newest first."""
    query = "SELECT * FROM study_sessions"
    params: list[Any] = []

    if subject and subject.strip() and subject != "All Subjects":
        query += " WHERE subject = ?"
        params.append(subject.strip())

    query += " ORDER BY id DESC LIMIT ?"
    params.append(limit)

    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(query, tuple(params))
        rows = cursor.fetchall()
        return [dict(r) for r in rows]


def delete_study_session(session_id: int) -> bool:
    """Deletes a study session by ID."""
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM study_sessions WHERE id = ?", (session_id,))
        return cursor.rowcount > 0


# The backfilled row covers every day before the first recorded goal change
GOAL_HISTORY_EPOCH = "1970-01-01"


def _goal_timeline(conn) -> list[tuple[str, int]]:
    """
    Returns (effective_date, goal_minutes) oldest-first, backfilling once from
    the legacy single-value setting so existing histories are preserved.
    """
    rows = conn.execute(
        "SELECT effective_date, goal_minutes FROM study_goal_history ORDER BY effective_date"
    ).fetchall()
    if rows:
        return [(r[0], int(r[1])) for r in rows]

    legacy_goal = DEFAULT_STUDY_DAILY_GOAL
    legacy = conn.execute("SELECT value FROM study_settings WHERE key = ?", (DAILY_GOAL_KEY,)).fetchone()
    if legacy is not None:
        try:
            legacy_goal = max(1, min(1440, int(legacy[0])))
        except (TypeError, ValueError):
            pass

    conn.execute(
        "INSERT OR IGNORE INTO study_goal_history (effective_date, goal_minutes, updated_at) VALUES (?, ?, ?)",
        (GOAL_HISTORY_EPOCH, legacy_goal, datetime.now().isoformat()),
    )
    rows = conn.execute(
        "SELECT effective_date, goal_minutes FROM study_goal_history ORDER BY effective_date"
    ).fetchall()
    return [(r[0], int(r[1])) for r in rows]


def _goal_for_date(timeline: list[tuple[str, int]], day_iso: str) -> int:
    """The goal that was in force on `day_iso`: the latest change on or before it."""
    active = DEFAULT_STUDY_DAILY_GOAL
    for effective_date, goal_minutes in timeline:
        if effective_date <= day_iso:
            active = goal_minutes
        else:
            break
    return active


def get_goal_history() -> list[dict[str, Any]]:
    """Returns every recorded goal change, oldest first."""
    with db_session() as conn:
        timeline = _goal_timeline(conn)
    return [{"effective_date": day, "goal_minutes": goal} for day, goal in timeline]


def get_daily_goal_minutes(for_date: str | None = None) -> int:
    """
    Returns the daily focus goal that was active on `for_date` (default: today).

    Past days therefore keep the goal they were studied under, even after the
    goal is changed.
    """
    target = for_date or date.today().isoformat()
    with db_session() as conn:
        timeline = _goal_timeline(conn)
    return _goal_for_date(timeline, target)


def set_daily_goal_minutes(minutes: int) -> int:
    """
    Sets today's focus goal (clamped to 1-1440) and records it in the history
    from today on. Days before today keep their own, earlier goals.
    """
    cleaned = max(1, min(1440, int(minutes)))
    now = datetime.now().isoformat()
    today_iso = date.today().isoformat()

    with db_session() as conn:
        _goal_timeline(conn)  # backfill before the first recorded change
        conn.execute(
            "INSERT INTO study_goal_history (effective_date, goal_minutes, updated_at) VALUES (?, ?, ?) "
            "ON CONFLICT(effective_date) DO UPDATE SET goal_minutes = excluded.goal_minutes, "
            "updated_at = excluded.updated_at",
            (today_iso, cleaned, now),
        )
        conn.execute(
            "INSERT OR REPLACE INTO study_settings (key, value, updated_at) VALUES (?, ?, ?)",
            (DAILY_GOAL_KEY, str(cleaned), now),
        )
    return cleaned


# --------------------------------------------------------------------------- #
# Subject deadlines & pace
# --------------------------------------------------------------------------- #

def _parse_iso_date(value: str) -> date:
    """Parses a YYYY-MM-DD string into a date."""
    try:
        return datetime.strptime(str(value), "%Y-%m-%d").date()
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid date '{value}', expected YYYY-MM-DD.") from exc


def set_study_target(subject: str, target_date: str, estimated_hours: float) -> dict[str, Any]:
    """
    Creates or updates one subject's deadline and total effort estimate.

    `estimated_hours` is the total time needed to finish the subject, not a
    per-day figure — the per-day requirement is derived from the deadline.
    """
    cleaned_subject = (subject or "").strip()
    if not cleaned_subject:
        raise ValueError("Subject is required.")

    deadline = _parse_iso_date(target_date)
    hours = float(estimated_hours)
    if hours <= 0:
        raise ValueError("Estimated hours must be greater than zero.")
    estimated_minutes = max(15, min(60000, int(round(hours * 60))))

    now = datetime.now().isoformat()
    with db_session() as conn:
        existing = conn.execute(
            "SELECT created_at FROM study_targets WHERE subject = ?", (cleaned_subject,)
        ).fetchone()
        conn.execute(
            "INSERT INTO study_targets (subject, target_date, estimated_minutes, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?) "
            "ON CONFLICT(subject) DO UPDATE SET target_date = excluded.target_date, "
            "estimated_minutes = excluded.estimated_minutes, updated_at = excluded.updated_at",
            (cleaned_subject, deadline.isoformat(), estimated_minutes, existing[0] if existing else now, now),
        )

    return {
        "subject": cleaned_subject,
        "target_date": deadline.isoformat(),
        "estimated_minutes": estimated_minutes,
    }


def delete_study_target(subject: str) -> bool:
    """Removes a subject's deadline target."""
    with db_session() as conn:
        cursor = conn.execute("DELETE FROM study_targets WHERE subject = ?", ((subject or "").strip(),))
        return cursor.rowcount > 0


def _recent_subject_stats(today: date, window_days: int = FORECAST_WINDOW_DAYS) -> dict[str, dict[str, int]]:
    """
    Focus minutes per subject over the trailing window, plus that subject's best
    single day. This is the "recent study rate" every forecast is measured against.
    """
    start = (today - timedelta(days=window_days - 1)).isoformat()
    with db_session() as conn:
        rows = conn.execute(
            f"""
            SELECT subject, date, SUM(duration_minutes) AS minutes
            FROM study_sessions
            WHERE {FOCUS_FILTER_SQL} AND date >= ? AND date <= ?
            GROUP BY subject, date
            """,
            (start, today.isoformat()),
        ).fetchall()

    stats: dict[str, dict[str, int]] = {}
    for subject, _day, minutes in rows:
        entry = stats.setdefault(subject, {"minutes": 0, "best_day": 0})
        entry["minutes"] += int(minutes or 0)
        entry["best_day"] = max(entry["best_day"], int(minutes or 0))
    return stats


def _pace_row(
    subject: str,
    target_date: str,
    estimated_minutes: int,
    created_at: str,
    studied_minutes: int,
    today: date,
    recent_stats: dict[str, dict[str, int]] | None = None,
    window_days: int = FORECAST_WINDOW_DAYS,
) -> dict[str, Any]:
    """
    Pace numbers for one subject: how far along, what is left per day, whether
    that daily average is realistic given your recent rate, and the date you
    would actually finish at that rate.
    """
    deadline = _parse_iso_date(target_date)
    created = _parse_iso_date(str(created_at)[:10])

    days_left = (deadline - today).days
    total_days = max(1, (deadline - created).days)
    elapsed_days = min(total_days, max(0, (today - created).days))
    remaining = max(0, estimated_minutes - studied_minutes)

    # Linear expectation for how much should be done by today. On the day the
    # target is created nothing is due yet, so a fresh target starts "on pace".
    # A deadline that has already passed expects the whole estimate.
    expected_minutes = int(round(estimated_minutes * elapsed_days / total_days))
    if days_left < 0:
        expected_minutes = int(estimated_minutes)

    # Today still counts as a working day, so a deadline today means "all of it today"
    days_to_work = max(1, days_left + 1)
    required_per_day = (remaining + days_to_work - 1) // days_to_work

    # Recent rate: focus minutes per calendar day over the trailing window
    stats = (recent_stats or {}).get(subject, {})
    recent_minutes = int(stats.get("minutes", 0))
    best_day = int(stats.get("best_day", 0))
    recent_rate = recent_minutes / float(window_days)

    # Projection: at the recent rate, when does the remaining work run out?
    # Today counts as a working day, matching the required-per-day maths above,
    # so a rate that satisfies `required_per_day` always forecasts on time.
    if remaining <= 0:
        forecast = today
    elif recent_rate > 0:
        forecast = today + timedelta(days=max(0, math.ceil(remaining / recent_rate) - 1))
    else:
        forecast = None
    days_late = (forecast - deadline).days if forecast else None

    # Achievability, judged against what you have actually been doing
    if remaining <= 0:
        feasibility = "done"
        note = "estimate complete"
    elif days_left < 0:
        feasibility = "missed"
        note = f"deadline passed with {format_minutes_short(remaining)} left"
    elif required_per_day <= recent_rate:
        feasibility = "achievable"
        note = (
            f"needs {format_minutes_short(required_per_day)}/day — you already average "
            f"{format_minutes_short(round(recent_rate))}/day"
        )
    elif required_per_day <= max(best_day, recent_rate):
        feasibility = "stretch"
        note = (
            f"needs {format_minutes_short(required_per_day)}/day — above your "
            f"{format_minutes_short(round(recent_rate))}/day average, but under your "
            f"best day of {format_minutes_short(best_day)}"
        )
    else:
        feasibility = "unlikely"
        note = (
            f"needs {format_minutes_short(required_per_day)}/day — never done since you "
            f"average {format_minutes_short(round(recent_rate))}/day (best day "
            f"{format_minutes_short(best_day)})"
        )

    return {
        "subject": subject,
        "target_date": deadline.isoformat(),
        "created_at": created.isoformat(),
        "estimated_minutes": int(estimated_minutes),
        "studied_minutes": int(studied_minutes),
        "remaining_minutes": remaining,
        "days_left": days_left,
        "days_to_work": days_to_work,
        "required_per_day": required_per_day,
        "expected_minutes": expected_minutes,
        "behind_minutes": max(0, expected_minutes - studied_minutes),
        "on_pace": studied_minutes >= expected_minutes,
        "overdue": days_left < 0 and remaining > 0,
        "progress": min(1.0, round(studied_minutes / estimated_minutes, 4)) if estimated_minutes else 0.0,
        # Forecast & feasibility
        "recent_minutes": recent_minutes,
        "recent_rate": round(recent_rate, 2),
        "best_day": best_day,
        "forecast_finish": forecast.isoformat() if forecast else None,
        "days_late": days_late,
        "feasibility": feasibility,
        "feasibility_note": note,
    }


def get_study_targets() -> list[dict[str, Any]]:
    """Every subject target with live pace numbers, soonest deadline first."""
    today = date.today()
    with db_session() as conn:
        rows = conn.execute(
            f"""
            SELECT t.subject, t.target_date, t.estimated_minutes, t.created_at,
                   COALESCE(SUM(s.duration_minutes), 0) AS studied
            FROM study_targets t
            LEFT JOIN study_sessions s ON s.subject = t.subject AND {FOCUS_FILTER_SQL}
            GROUP BY t.subject, t.target_date, t.estimated_minutes, t.created_at
            """
        ).fetchall()

    recent = _recent_subject_stats(today)
    targets = [
        _pace_row(row[0], row[1], row[2], row[3], row[4] or 0, today, recent)
        for row in rows
    ]
    return sorted(targets, key=lambda t: (t["target_date"], t["subject"]))


def get_pace_summary() -> dict[str, Any]:
    """Aggregates every subject target into the headline "what do I need today" numbers."""
    targets = get_study_targets()
    if not targets:
        return {
            "subjects": [],
            "subject_count": 0,
            "total_estimated_minutes": 0,
            "total_studied_minutes": 0,
            "total_remaining_minutes": 0,
            "required_per_day": 0,
            "on_pace": True,
            "behind_minutes": 0,
            "nearest_target_date": None,
            "nearest_days_left": None,
            "late_subject_count": 0,
            "worst_days_late": 0,
            "unlikely_subject_count": 0,
        }

    soonest = min(targets, key=lambda t: t["target_date"])
    late = [t for t in targets if (t["days_late"] or 0) > 0]
    return {
        "subjects": targets,
        "subject_count": len(targets),
        "total_estimated_minutes": sum(t["estimated_minutes"] for t in targets),
        "total_studied_minutes": sum(t["studied_minutes"] for t in targets),
        "total_remaining_minutes": sum(t["remaining_minutes"] for t in targets),
        "required_per_day": sum(t["required_per_day"] for t in targets),
        "on_pace": all(t["on_pace"] for t in targets),
        "behind_minutes": sum(t["behind_minutes"] for t in targets),
        "nearest_target_date": soonest["target_date"],
        "nearest_days_left": soonest["days_left"],
        "late_subject_count": len(late),
        "worst_days_late": max((t["days_late"] or 0) for t in late) if late else 0,
        "unlikely_subject_count": sum(1 for t in targets if t["feasibility"] == "unlikely"),
    }


def get_goal_pace_gap() -> dict[str, Any]:
    """
    Reconciles the two targets that now coexist: the flat daily goal and the
    average the deadlines actually demand. A positive gap means the goal is
    too low to finish on time.
    """
    summary = get_pace_summary()
    goal = get_daily_goal_minutes()
    required = summary["required_per_day"]
    return {
        "has_targets": summary["subject_count"] > 0,
        "goal_minutes": goal,
        "required_per_day": required,
        "gap_minutes": required - goal,
        "suggested_goal": max(1, min(1440, required)),
    }


def get_pace_streak(lookback_days: int = 45) -> dict[str, Any]:
    """
    Consecutive days you hit that day's share of every active deadline, not just
    the flat daily goal. Today not being met yet does not break yesterday's run.
    """
    today = date.today()
    targets = get_study_targets()
    if not targets:
        return {"streak": 0, "required_today": 0, "met_today": True, "has_targets": False}

    with db_session() as conn:
        rows = conn.execute(
            f"""
            SELECT date, SUM(duration_minutes) AS minutes
            FROM study_sessions
            WHERE {FOCUS_FILTER_SQL} AND date >= ? AND date <= ?
            GROUP BY date
            """,
            ((today - timedelta(days=lookback_days)).isoformat(), today.isoformat()),
        ).fetchall()
    logged = {row[0]: int(row[1] or 0) for row in rows}

    def required_on(day: date) -> int:
        """Linear per-day share of every target whose window contains `day`."""
        total = 0
        for t in targets:
            created = _parse_iso_date(str(t.get("created_at") or t["target_date"])[:10]) \
                if t.get("created_at") else None
            deadline = _parse_iso_date(t["target_date"])
            start = created or deadline
            if not (start <= day <= deadline):
                continue
            span = max(1, (deadline - start).days + 1)
            total += math.ceil(t["estimated_minutes"] / span)
        return total

    streak = 0
    met_today = True
    required_today = required_on(today)
    for offset in range(lookback_days + 1):
        day = today - timedelta(days=offset)
        required = required_on(day)
        if offset == 0:
            met_today = required == 0 or logged.get(day.isoformat(), 0) >= required
            if met_today and required > 0:
                streak += 1
            continue  # an unfinished today is not a broken streak
        if required == 0:
            continue  # rest/planning days don't break pace
        if logged.get(day.isoformat(), 0) >= required:
            streak += 1
        else:
            break

    return {
        "streak": streak,
        "required_today": required_today,
        "met_today": met_today,
        "has_targets": True,
    }


def format_minutes_short(total_minutes: int) -> str:
    """Compact '2h 15m' / '45m' rendering for the pulse and briefing."""
    minutes = max(0, int(total_minutes))
    hours, mins = divmod(minutes, 60)
    if hours and mins:
        return f"{hours}h {mins}m"
    if hours:
        return f"{hours}h"
    return f"{mins}m"


def get_pace_briefing() -> dict[str, Any]:
    """
    A compact deadline-pace summary for the dashboard pulse and daily briefing:
    the nearest deadline, the average needed per day, and whether you are on pace.
    """
    summary = get_pace_summary()
    if not summary["subject_count"]:
        return {"has_targets": False}

    nearest = min(summary["subjects"], key=lambda t: t["target_date"])
    days_left = nearest["days_left"]
    if days_left < 0:
        timing = f"deadline passed {-days_left} day(s) ago"
    elif days_left == 0:
        timing = "due today"
    else:
        timing = f"{days_left} day(s) left"

    behind_text = format_minutes_short(summary["behind_minutes"])
    forecast_text = None
    if nearest.get("forecast_finish"):
        finish_label = datetime.strptime(nearest["forecast_finish"], "%Y-%m-%d").strftime("%b %d")
        days_late = nearest.get("days_late") or 0
        if days_late > 0:
            forecast_text = f"At your current rate you'd finish {finish_label}, {days_late} day(s) late."
        else:
            forecast_text = f"At your current rate you'd finish {finish_label}, on time."

    return {
        "forecast_finish": nearest.get("forecast_finish"),
        "days_late": nearest.get("days_late"),
        "forecast_text": forecast_text,
        "feasibility": nearest.get("feasibility"),
        "feasibility_note": nearest.get("feasibility_note"),
        "has_targets": True,
        "subject": nearest["subject"],
        "target_date": nearest["target_date"],
        "days_left": days_left,
        "timing": timing,
        "required_per_day": summary["required_per_day"],
        "required_per_day_text": format_minutes_short(summary["required_per_day"]),
        "on_pace": summary["on_pace"],
        "behind_minutes": summary["behind_minutes"],
        "behind_text": behind_text,
        "status": "on pace" if summary["on_pace"] else f"{behind_text} behind",
        "subject_count": summary["subject_count"],
    }


def get_study_metrics() -> dict[str, Any]:
    """
    Computes executive metrics for focus time, daily goal progress,
    streaks, subject breakdowns, and partner analytics.

    Break sessions are excluded from every focus figure, and the streak only
    advances on days that reach the saved daily focus goal.
    """
    today_iso = date.today().isoformat()
    goal_minutes = get_daily_goal_minutes()

    with db_session() as conn:
        cursor = conn.cursor()

        # All-time focus totals (break sessions never count as focus time)
        cursor.execute(
            f"SELECT COUNT(*), COALESCE(SUM(duration_minutes), 0) FROM study_sessions WHERE {FOCUS_FILTER_SQL}"
        )
        row = cursor.fetchone()
        total_sessions = row[0] or 0
        total_minutes = row[1] or 0

        # Break time tracked separately so rest is visible but never counted
        cursor.execute(
            f"SELECT COUNT(*), COALESCE(SUM(duration_minutes), 0) FROM study_sessions WHERE {BREAK_FILTER_SQL}"
        )
        b_row = cursor.fetchone()
        total_breaks = b_row[0] or 0
        break_minutes = b_row[1] or 0

        # Today's focus minutes and sessions
        cursor.execute(
            f"SELECT COUNT(*), COALESCE(SUM(duration_minutes), 0) FROM study_sessions "
            f"WHERE date = ? AND {FOCUS_FILTER_SQL}",
            (today_iso,),
        )
        t_row = cursor.fetchone()
        today_sessions = t_row[0] or 0
        today_minutes = t_row[1] or 0

        cursor.execute(
            f"SELECT COUNT(*), COALESCE(SUM(duration_minutes), 0) FROM study_sessions "
            f"WHERE date = ? AND {BREAK_FILTER_SQL}",
            (today_iso,),
        )
        tb_row = cursor.fetchone()
        today_breaks = tb_row[0] or 0
        today_break_minutes = tb_row[1] or 0

        # Top studied subject (focus sessions only)
        cursor.execute(
            f"""
            SELECT subject, SUM(duration_minutes) as total_m
            FROM study_sessions
            WHERE {FOCUS_FILTER_SQL}
            GROUP BY subject
            ORDER BY total_m DESC
            LIMIT 1
            """
        )
        top_sub_row = cursor.fetchone()
        top_subject = top_sub_row[0] if top_sub_row else "None yet"

        # Daily focus totals feed the goal-based streak engine
        cursor.execute(
            f"""
            SELECT date, SUM(duration_minutes) as total_m
            FROM study_sessions
            WHERE {FOCUS_FILTER_SQL}
            GROUP BY date
            """
        )
        daily_focus = {r[0]: (r[1] or 0) for r in cursor.fetchall()}

        # Score every day against the goal that was active on that day, so
        # changing the goal today never rewrites an earlier streak.
        timeline = _goal_timeline(conn)
        goal_days = {d: m for d, m in daily_focus.items() if m >= _goal_for_date(timeline, d)}

        # Streak = consecutive days that reached the daily focus goal.
        # Today is still in progress, so an unmet today falls back to yesterday
        # instead of showing a broken streak early in the day.
        streak = 0
        check_date = date.today()
        if check_date.isoformat() not in goal_days:
            check_date = check_date - timedelta(days=1)

        while check_date.isoformat() in goal_days:
            streak += 1
            check_date = check_date - timedelta(days=1)

        # Subject breakdown (focus sessions only)
        cursor.execute(
            f"""
            SELECT subject, SUM(duration_minutes) as total_m
            FROM study_sessions
            WHERE {FOCUS_FILTER_SQL}
            GROUP BY subject
            ORDER BY total_m DESC
            LIMIT 5
            """
        )
        subject_breakdown = {r[0]: r[1] for r in cursor.fetchall()}

        # Companion (digital partner) bond breakdown (focus sessions only)
        cursor.execute(
            f"""
            SELECT partner_type, SUM(duration_minutes) as total_m
            FROM study_sessions
            WHERE {FOCUS_FILTER_SQL}
            GROUP BY partner_type
            ORDER BY total_m DESC
            """
        )
        partner_breakdown = {r[0]: r[1] for r in cursor.fetchall()}

        # Today's focus minutes per companion
        cursor.execute(
            f"""
            SELECT partner_type, SUM(duration_minutes)
            FROM study_sessions
            WHERE date = ? AND {FOCUS_FILTER_SQL}
            GROUP BY partner_type
            """,
            (today_iso,),
        )
        partner_today = {r[0]: r[1] for r in cursor.fetchall()}

        # Last 7 days trend
        last_7_days: dict[str, int] = {}
        for i in range(6, -1, -1):
            d_str = (date.today() - timedelta(days=i)).isoformat()
            last_7_days[d_str] = 0

        cursor.execute(
            f"""
            SELECT date, SUM(duration_minutes)
            FROM study_sessions
            WHERE date >= ? AND {FOCUS_FILTER_SQL}
            GROUP BY date
            """,
            (list(last_7_days.keys())[0],),
        )
        for d_key, d_sum in cursor.fetchall():
            if d_key in last_7_days:
                last_7_days[d_key] = d_sum

    return {
        "total_sessions": total_sessions,
        "total_minutes": total_minutes,
        "total_hours": round(total_minutes / 60.0, 1),
        "total_breaks": total_breaks,
        "break_minutes": break_minutes,
        "today_sessions": today_sessions,
        "today_minutes": today_minutes,
        "today_hours": round(today_minutes / 60.0, 1),
        "today_breaks": today_breaks,
        "today_break_minutes": today_break_minutes,
        "top_subject": top_subject,
        "current_streak": streak,
        "daily_goal_minutes": goal_minutes,
        "today_goal_met": today_minutes >= goal_minutes,
        "goal_progress": min(1.0, round(today_minutes / max(1, goal_minutes), 4)),
        "minutes_to_goal": max(0, goal_minutes - today_minutes),
        "days_goal_met": len(goal_days),
        "subject_breakdown": subject_breakdown,
        "partner_breakdown": partner_breakdown,
        "partner_today": partner_today,
        "last_7_days": last_7_days,
    }


# --------------------------------------------------------------------------- #
# Preferences, companion bond & custom presets
# --------------------------------------------------------------------------- #

PARTNER_KEY = "partner"
PARTNER_NAME_KEY = "partner_custom_name"
CHIME_KEY = "chime_enabled"
PRESETS_KEY = "custom_presets"
ACTIVE_SESSION_KEY = "active_session"


def _read_setting(key: str, default: str | None = None) -> str | None:
    """Reads a single study preference value."""
    with db_session() as conn:
        row = conn.execute("SELECT value FROM study_settings WHERE key = ?", (key,)).fetchone()
    return row[0] if row is not None else default


def _write_setting(key: str, value: str) -> None:
    """Writes a single study preference value."""
    with db_session() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO study_settings (key, value, updated_at) VALUES (?, ?, ?)",
            (key, str(value), datetime.now().isoformat()),
        )


def get_saved_partner() -> str:
    """Returns the companion chosen last time, so it survives restarts."""
    return normalize_partner_name(_read_setting(PARTNER_KEY, "Rabbit") or "Rabbit")


def save_partner(partner_name: str) -> str:
    """Persists the active companion."""
    species = normalize_partner_name(partner_name)
    _write_setting(PARTNER_KEY, species)
    return species


def get_saved_partner_name() -> str:
    """Returns the custom companion name chosen by the user, default 'Nova'."""
    val = _read_setting(PARTNER_NAME_KEY, "Nova")
    return (val or "").strip() or "Nova"


def save_partner_name(name: str) -> str:
    """Persists the user's custom companion name."""
    clean = (name or "").strip() or "Nova"
    _write_setting(PARTNER_NAME_KEY, clean)
    return clean


def get_chime_enabled() -> bool:
    """Whether the clock should play its completion chime."""
    return (_read_setting(CHIME_KEY, "1") or "1") == "1"


def set_chime_enabled(enabled: bool) -> bool:
    """Toggles the completion chime."""
    _write_setting(CHIME_KEY, "1" if enabled else "0")
    return bool(enabled)


def get_custom_presets() -> list[dict[str, Any]]:
    """Returns the user's saved clock presets (label + minutes)."""
    raw = _read_setting(PRESETS_KEY)
    if not raw:
        return []

    try:
        data = json.loads(raw)
    except (TypeError, ValueError):
        return []

    presets: list[dict[str, Any]] = []
    for item in data if isinstance(data, list) else []:
        if not isinstance(item, dict):
            continue
        try:
            label = str(item.get("label", "")).strip()[:24] or "Focus"
            minutes = max(1, min(240, int(item.get("minutes", 30))))
        except (TypeError, ValueError):
            continue
        presets.append({"label": label, "minutes": minutes})
    return presets[:STUDY_MAX_CUSTOM_PRESETS]


def save_custom_preset(label: str, minutes: int, replace: bool = True) -> list[dict[str, Any]]:
    """Adds (or replaces) a named clock preset."""
    cleaned_minutes = max(1, min(240, int(minutes)))
    cleaned_label = (label or "").strip()[:24] or f"{cleaned_minutes}m Focus"
    presets = get_custom_presets()

    if replace:
        presets = [p for p in presets if p["label"].lower() != cleaned_label.lower()]
    presets.append({"label": cleaned_label, "minutes": cleaned_minutes})
    presets = presets[-STUDY_MAX_CUSTOM_PRESETS:]
    _write_setting(PRESETS_KEY, json.dumps(presets))
    return presets


def delete_custom_preset(label: str) -> list[dict[str, Any]]:
    """Removes a saved clock preset by label."""
    cleaned = (label or "").strip().lower()
    presets = [p for p in get_custom_presets() if p["label"].lower() != cleaned]
    _write_setting(PRESETS_KEY, json.dumps(presets))
    return presets


def get_bond(partner_name: str) -> dict[str, Any]:
    """Levels up the companion as you accumulate focused minutes together."""
    species = normalize_partner_name(partner_name)
    with db_session() as conn:
        row = conn.execute(
            f"SELECT COALESCE(SUM(duration_minutes), 0), COUNT(*) FROM study_sessions "
            f"WHERE partner_type = ? AND {FOCUS_FILTER_SQL}",
            (species,),
        ).fetchone()

    minutes = int(row[0] or 0)
    sessions = int(row[1] or 0)
    into_level = minutes % STUDY_BOND_MINUTES_PER_LEVEL
    level = 1 + minutes // STUDY_BOND_MINUTES_PER_LEVEL

    return {
        "partner": species,
        "minutes": minutes,
        "sessions": sessions,
        "level": level,
        "minutes_into_level": into_level,
        "minutes_to_next": STUDY_BOND_MINUTES_PER_LEVEL - into_level,
        "progress": round(into_level / STUDY_BOND_MINUTES_PER_LEVEL, 3),
    }


# --------------------------------------------------------------------------- #
# Focus patterns: time-of-day and neglected subjects
# --------------------------------------------------------------------------- #


def get_hourly_focus() -> dict[int, int]:
    """Maps each hour of the day (0-23) to focused minutes started in that hour."""
    with db_session() as conn:
        rows = conn.execute(
            f"""
            SELECT CAST(substr(created_at, 12, 2) AS INTEGER) AS hr, SUM(duration_minutes)
            FROM study_sessions
            WHERE {FOCUS_FILTER_SQL} AND length(created_at) >= 13
            GROUP BY hr
            """
        ).fetchall()
    return {int(r[0]): int(r[1] or 0) for r in rows if r[0] is not None}


def get_best_focus_hour() -> dict[str, Any] | None:
    """Finds the hour of day where the most focused minutes are accumulated."""
    hourly = get_hourly_focus()
    if not hourly:
        return None

    hour, minutes = max(hourly.items(), key=lambda item: item[1])
    return {
        "hour": hour,
        "minutes": minutes,
        "label": f"{hour:02d}:00 - {(hour + 1) % 24:02d}:00",
        "is_late": hour >= 21 or hour < 5,
    }


def get_neglected_subjects(days: int = STUDY_NEGLECTED_AFTER_DAYS) -> list[dict[str, Any]]:
    """Subjects that have not been studied for at least `days` days."""
    with db_session() as conn:
        rows = conn.execute(
            f"""
            SELECT subject, MAX(date) AS last_date, COALESCE(SUM(duration_minutes), 0) AS total_m
            FROM study_sessions
            WHERE {FOCUS_FILTER_SQL}
            GROUP BY subject
            """
        ).fetchall()

    today = date.today()
    neglected: list[dict[str, Any]] = []
    for row in rows:
        try:
            last_day = date.fromisoformat(row[1])
        except (TypeError, ValueError):
            continue
        days_ago = (today - last_day).days
        if days_ago >= days:
            neglected.append(
                {
                    "subject": row[0],
                    "last_date": row[1],
                    "days_ago": days_ago,
                    "total_minutes": int(row[2] or 0),
                }
            )

    return sorted(neglected, key=lambda item: -item["days_ago"])


# --------------------------------------------------------------------------- #
# Tracked sessions (start now, auto-log on completion)
# --------------------------------------------------------------------------- #


def start_tracked_session(
    subject: str,
    planned_minutes: int,
    session_type: str = "Pomodoro",
    partner_type: str | None = None,
) -> dict[str, Any]:
    """
    Starts a session whose clock keeps running across reruns and is auto-logged.

    `planned_minutes=0` starts an open-ended session (the clock's stopwatch):
    it counts up and is only logged when the user finishes it by hand.
    """
    planned = int(planned_minutes)
    allowed_types = list(STUDY_FOCUS_SESSION_TYPES) + list(STUDY_BREAK_SESSION_TYPES)
    payload = {
        "started_at": datetime.now().isoformat(),
        "subject": (subject or "").strip() or "General Study",
        "planned_minutes": 0 if planned <= 0 else max(1, min(240, planned)),
        "session_type": session_type if session_type in allowed_types else "Pomodoro",
        "partner_type": normalize_partner_name(partner_type or get_saved_partner()),
    }
    _write_setting(ACTIVE_SESSION_KEY, json.dumps(payload))
    return payload


def get_active_session() -> dict[str, Any] | None:
    """Returns the in-flight tracked session with live elapsed/remaining values."""
    raw = _read_setting(ACTIVE_SESSION_KEY)
    if not raw:
        return None

    try:
        payload = json.loads(raw)
        started = datetime.fromisoformat(payload["started_at"])
        planned = max(0, int(payload["planned_minutes"]))
    except (TypeError, ValueError, KeyError):
        return None

    elapsed_seconds = max(0, int((datetime.now() - started).total_seconds()))
    planned_seconds = planned * 60
    payload["planned_minutes"] = planned
    payload["elapsed_seconds"] = elapsed_seconds
    payload["elapsed_minutes"] = elapsed_seconds // 60
    payload["remaining_seconds"] = max(0, planned_seconds - elapsed_seconds) if planned else 0
    payload["is_complete"] = bool(planned) and elapsed_seconds >= planned_seconds
    payload["progress"] = min(1.0, elapsed_seconds / planned_seconds) if planned else 0.0
    return payload


def clear_active_session() -> None:
    """Discards the in-flight tracked session without logging it."""
    _write_setting(ACTIVE_SESSION_KEY, "")


def extend_tracked_session(minutes: int = 5) -> dict[str, Any] | None:
    """Adds minutes to the in-flight session (the clock's +5 MIN button)."""
    raw = _read_setting(ACTIVE_SESSION_KEY)
    if not raw:
        return None
    try:
        payload = json.loads(raw)
        planned = int(payload.get("planned_minutes") or 0)
    except (TypeError, ValueError):
        return None

    if planned <= 0:
        return None

    payload["planned_minutes"] = min(240, planned + max(1, int(minutes)))
    _write_setting(ACTIVE_SESSION_KEY, json.dumps(payload))
    return get_active_session()


def finish_tracked_session(
    notes: str = "",
    completed: bool = False,
    document_id: int | None = None,
) -> dict[str, Any] | None:
    """Logs the in-flight session to the ledger and clears it."""
    active = get_active_session()
    if active is None:
        return None

    if completed and active["planned_minutes"] > 0:
        minutes = active["planned_minutes"]
    else:
        minutes = max(1, active["elapsed_minutes"])
    minutes = max(1, min(240, minutes))

    session_id = log_study_session(
        subject=active["subject"],
        duration_minutes=minutes,
        session_type=active["session_type"],
        partner_type=active["partner_type"],
        notes=notes,
    )
    if document_id:
        attach_document(session_id, int(document_id))
    clear_active_session()

    return {
        "id": session_id,
        "subject": active["subject"],
        "minutes": minutes,
        "partner": active["partner_type"],
        "completed": completed,
    }


# --------------------------------------------------------------------------- #
# Document-linked study and export
# --------------------------------------------------------------------------- #


def attach_document(session_id: int, document_id: int) -> None:
    """Links a study session to the document that was being studied."""
    with db_session() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO study_session_documents (session_id, document_id) VALUES (?, ?)",
            (int(session_id), int(document_id)),
        )


def get_session_document_map(limit: int = 60) -> dict[int, str]:
    """Maps recent session ids to the filename they were studied from."""
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT sd.session_id, d.filename
            FROM study_session_documents sd
            JOIN documents d ON d.id = sd.document_id
            ORDER BY sd.session_id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return {int(r[0]): r[1] for r in rows}


def get_document_review_prompt(document_id: int) -> dict[str, Any] | None:
    """Builds an active-recall prompt from a random chunk of a document."""
    with db_session() as conn:
        doc = conn.execute("SELECT id, filename FROM documents WHERE id = ?", (document_id,)).fetchone()
        if doc is None:
            return None
        chunk = conn.execute(
            "SELECT chunk_text FROM document_chunks WHERE document_id = ? ORDER BY RANDOM() LIMIT 1",
            (int(document_id),),
        ).fetchone()

    filename = doc[1]
    if chunk is None:
        return {
            "filename": filename,
            "excerpt": "",
            "question": f"Write down the three biggest ideas you remember from {filename}.",
        }

    text = (chunk[0] or "").strip()
    excerpt = text[:420].rsplit(" ", 1)[0] + ("…" if len(text) > 420 else "")
    return {
        "filename": filename,
        "excerpt": excerpt,
        "question": f"Before reading on: what are the two most important points in this section of {filename}?",
    }


def export_sessions_csv() -> str:
    """Exports the full study ledger as CSV text."""
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT id, date, subject, session_type, partner_type, duration_minutes, notes, created_at
            FROM study_sessions
            ORDER BY id DESC
            """
        ).fetchall()
        document_map = get_session_document_map(limit=100000)

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "id", "date", "subject", "session_type", "counts_as_focus",
            "partner", "minutes", "document", "notes", "created_at",
        ]
    )
    for row in rows:
        writer.writerow(
            [
                row[0],
                row[1],
                row[2],
                row[3],
                "yes" if row[3] not in ("Short Break", "Long Break") else "no",
                row[4],
                row[5],
                document_map.get(int(row[0]), ""),
                row[6],
                row[7],
            ]
        )
    return buffer.getvalue()


# --------------------------------------------------------------------------- #
# Reactive Companion Evolution, Moods & Outfits
# --------------------------------------------------------------------------- #

OUTFIT_MILESTONES = [
    {"id": "casual", "name": "Casual Cozy", "icon": "🌱", "req_days": 0, "req_hours": 0.0, "desc": "Clean and comfy everyday style."},
    {"id": "scarf", "name": "Lavender Scarf", "icon": "🧣", "req_days": 3, "req_hours": 2.0, "desc": "Warm, knitted pastel scarf for mindful focus."},
    {"id": "glasses", "name": "Scholar Glasses", "icon": "👓", "req_days": 7, "req_hours": 5.0, "desc": "Wire-rimmed spectacles worn by dedicated researchers."},
    {"id": "halo", "name": "Astral Halo & Wings", "icon": "👼", "req_days": 14, "req_hours": 10.0, "desc": "Luminous glowing aura of pure deep work."},
    {"id": "crown", "name": "Golden Royal Crown", "icon": "👑", "req_days": 30, "req_hours": 20.0, "desc": "Legendary golden coronet for streak royalty."},
]

AMBIENT_TRACKS = [
    {
        "id": "rain",
        "name": "Gentle Rain on Leaves",
        "icon": "🌧️",
        "url": "https://assets.mixkit.co/active_storage/sfx/2515/2515-preview.mp3",
    },
    {
        "id": "lofi",
        "name": "Cozy Lo-Fi Chill Beats",
        "icon": "☕",
        "url": "https://cdn.pixabay.com/download/audio/2022/05/27/audio_1808fbf07a.mp3",
    },
    {
        "id": "forest",
        "name": "Morning Forest Birds",
        "icon": "🌲",
        "url": "https://assets.mixkit.co/active_storage/sfx/1210/1210-preview.mp3",
    },
    {
        "id": "fan",
        "name": "Soft White Noise",
        "icon": "💨",
        "url": "https://assets.mixkit.co/active_storage/sfx/2568/2568-preview.mp3",
    },
]


def get_companion_mood(partner_name: str = "Nova") -> dict[str, str]:
    """
    Computes companion's live emotional state based on streaks, recent sessions, and time of day.
    """
    metrics = get_study_metrics()
    current_hour = datetime.now().hour
    streak = metrics["current_streak"]
    today_sessions = metrics["today_sessions"]

    # Sleepy late night or early morning without study
    if (current_hour >= 23 or current_hour < 6) and today_sessions == 0:
        return {
            "mood": "sleepy",
            "emoji": "😴",
            "tag": "Sleepy & Cozy",
            "quote": f"{partner_name} is yawning softly. Remember to rest well tonight, friend!",
            "animation": "floatSleepy",
        }

    # Proud if user has high streak
    if streak >= 7:
        return {
            "mood": "proud",
            "emoji": "👑",
            "tag": "Streak Master",
            "quote": f"Incredible {streak}-day momentum! {partner_name} is so inspired by your discipline!",
            "animation": "floatProud",
        }

    # Happy if goal was reached or session done today
    if metrics["today_goal_met"] or today_sessions >= 2:
        return {
            "mood": "happy",
            "emoji": "✨",
            "tag": "Radiant & Energized",
            "quote": f"Great work today! {partner_name} is dancing with joy from your focus!",
            "animation": "floatHappy",
        }

    # Default encouraging
    return {
        "mood": "focused",
        "emoji": "🌱",
        "tag": "Ready to Learn",
        "quote": f"{partner_name} is sitting cozily by your side, ready whenever you are.",
        "animation": "floatCozy",
    }


def get_unlocked_outfits() -> list[dict[str, Any]]:
    """Returns available and locked outfits based on user focus achievements."""
    metrics = get_study_metrics()
    streak = metrics["current_streak"]
    total_hours = metrics["total_hours"]

    results = []
    for item in OUTFIT_MILESTONES:
        unlocked = (streak >= item["req_days"]) or (total_hours >= item["req_hours"])
        results.append({
            **item,
            "unlocked": unlocked,
        })
    return results


def get_active_outfit() -> str:
    """Returns the id of the equipped outfit."""
    return _read_setting("active_outfit", "casual") or "casual"


def set_active_outfit(outfit_id: str) -> None:
    """Equips an unlocked outfit."""
    _write_setting("active_outfit", outfit_id)

