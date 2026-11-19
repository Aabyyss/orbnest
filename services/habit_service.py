"""
Habit Tracking & Streak Intelligence Service Module
Provides habit management, daily check-ins, consecutive streak calculation,
weekly completion matrices, and productivity adherence metrics.
"""

from datetime import datetime, date, timedelta
from typing import List, Dict, Any, Optional
from database.connection import db_session
from config.settings import HABIT_FREQUENCIES


def create_habit(
    name: str,
    description: str = "",
    frequency: str = "Daily",
    target_count: int = 1,
) -> int:
    """
    Creates a new trackable habit.
    
    Args:
        name: Name of habit (e.g. 'Read 30 mins', 'Morning Gym').
        description: Why it matters or details.
        frequency: 'Daily' or 'Weekly'.
        target_count: Target completions per interval (default 1).
        
    Returns:
        The newly created habit ID.
    """
    cleaned_name = name.strip()
    if not cleaned_name:
        raise ValueError("Habit name cannot be empty.")

    cleaned_freq = frequency.strip().capitalize()
    if cleaned_freq not in HABIT_FREQUENCIES:
        raise ValueError(f"Invalid frequency '{frequency}'. Allowed: {HABIT_FREQUENCIES}")

    try:
        val_target = int(target_count)
        if val_target < 1:
            val_target = 1
    except (TypeError, ValueError):
        val_target = 1

    created_at = datetime.now().isoformat()

    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO habits (name, description, frequency, target_count, created_at, is_active)
            VALUES (?, ?, ?, ?, ?, 1)
            """,
            (cleaned_name, description.strip(), cleaned_freq, val_target, created_at),
        )
        return int(cursor.lastrowid)


def get_habits(active_only: bool = True) -> List[Dict[str, Any]]:
    """Retrieves all habits with optional filtering by active status."""
    query = "SELECT * FROM habits"
    params: List[Any] = []
    if active_only:
        query += " WHERE is_active = 1"
    query += " ORDER BY id ASC"

    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)
        rows = cursor.fetchall()
        return [dict(r) for r in rows]


def get_habit_by_id(habit_id: int) -> Optional[Dict[str, Any]]:
    """Retrieves a single habit by ID."""
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM habits WHERE id = ?", (habit_id,))
        row = cursor.fetchone()
        return dict(row) if row else None


def update_habit(
    habit_id: int,
    name: str,
    description: str = "",
    frequency: str = "Daily",
    target_count: int = 1,
    is_active: int = 1,
) -> bool:
    """Updates habit properties."""
    cleaned_name = name.strip()
    if not cleaned_name:
        raise ValueError("Habit name cannot be empty.")

    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE habits
            SET name = ?, description = ?, frequency = ?, target_count = ?, is_active = ?
            WHERE id = ?
            """,
            (cleaned_name, description.strip(), frequency, target_count, is_active, habit_id),
        )
        return cursor.rowcount > 0


def delete_habit(habit_id: int) -> bool:
    """Deletes a habit and cascades removal of all associated logs."""
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM habits WHERE id = ?", (habit_id,))
        return cursor.rowcount > 0


def toggle_habit_log(habit_id: int, log_date: Optional[str] = None) -> bool:
    """
    Toggles a habit's completion status for a given day.
    If completed, deletes/clears it; if not completed, marks it done.
    """
    if not log_date:
        log_date = date.today().isoformat()

    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, completed_count FROM habit_logs WHERE habit_id = ? AND date = ?",
            (habit_id, log_date),
        )
        existing = cursor.fetchone()

        if existing and existing["completed_count"] > 0:
            # Already checked -> uncheck by removing record
            cursor.execute("DELETE FROM habit_logs WHERE id = ?", (existing["id"],))
            return False
        else:
            # Check it
            created_at = datetime.now().isoformat()
            cursor.execute(
                """
                INSERT INTO habit_logs (habit_id, date, completed_count, notes, created_at)
                VALUES (?, ?, 1, '', ?)
                ON CONFLICT(habit_id, date) DO UPDATE SET completed_count = 1
                """,
                (habit_id, log_date, created_at),
            )
            return True


def log_habit_progress(
    habit_id: int,
    log_date: str,
    completed_count: int = 1,
    notes: str = "",
) -> bool:
    """Explicitly records or updates habit count and notes for a date."""
    created_at = datetime.now().isoformat()
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO habit_logs (habit_id, date, completed_count, notes, created_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(habit_id, date) DO UPDATE SET
                completed_count = excluded.completed_count,
                notes = excluded.notes
            """,
            (habit_id, log_date, completed_count, notes.strip(), created_at),
        )
        return True


def get_habit_streak(habit_id: int) -> Dict[str, int]:
    """
    Calculates both the current active streak and the all-time best streak.
    
    A current streak is alive if completed today OR completed yesterday.
    """
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT date FROM habit_logs
            WHERE habit_id = ? AND completed_count > 0
            ORDER BY date ASC
            """,
            (habit_id,),
        )
        rows = cursor.fetchall()

    if not rows:
        return {"current_streak": 0, "longest_streak": 0}

    # Set of unique completed date objects
    completed_dates = {datetime.strptime(r["date"], "%Y-%m-%d").date() for r in rows}
    sorted_dates = sorted(completed_dates)

    # 1. Longest streak
    longest_streak = 0
    cur_run = 0
    prev_d: Optional[date] = None

    for d in sorted_dates:
        if prev_d is None or (d - prev_d).days == 1:
            cur_run += 1
        elif (d - prev_d).days > 1:
            cur_run = 1
        prev_d = d
        if cur_run > longest_streak:
            longest_streak = cur_run

    # 2. Current streak
    today = date.today()
    yesterday = today - timedelta(days=1)

    # Check for streak freeze dates
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT used_date FROM streak_freezes WHERE habit_id = ?", (habit_id,))
        frozen_dates = {datetime.strptime(r["used_date"], "%Y-%m-%d").date() for r in cursor.fetchall()}

    valid_streak_dates = completed_dates.union(frozen_dates)

    current_streak = 0
    # Determine anchor
    if today in valid_streak_dates:
        check_day = today
    elif yesterday in valid_streak_dates:
        check_day = yesterday
    else:
        check_day = None

    if check_day:
        while check_day in valid_streak_dates:
            current_streak += 1
            check_day -= timedelta(days=1)

    return {
        "current_streak": current_streak,
        "longest_streak": max(longest_streak, current_streak),
    }


def get_weekly_matrix(habit_ids: Optional[List[int]] = None) -> Dict[str, Any]:
    """
    Generates a 7-day historical matrix (up to today) for active habits.
    
    Returns:
        {
            "dates": ["YYYY-MM-DD", ...],
            "day_names": ["Mon", "Tue", ...],
            "habits": [
                {
                    "id": 1,
                    "name": "Exercise",
                    "history": [True, False, True, ...],
                    "week_completion_rate": 71.4,
                    "current_streak": 4
                }
            ]
        }
    """
    today = date.today()
    date_list = [today - timedelta(days=i) for i in reversed(range(7))]
    date_strings = [d.isoformat() for d in date_list]
    day_labels = [d.strftime("%a") for d in date_list]

    all_habits = get_habits(active_only=True)
    if habit_ids:
        all_habits = [h for h in all_habits if h["id"] in habit_ids]

    results = []
    with db_session() as conn:
        cursor = conn.cursor()
        for h in all_habits:
            cursor.execute(
                """
                SELECT date, completed_count FROM habit_logs
                WHERE habit_id = ? AND date >= ? AND date <= ?
                """,
                (h["id"], date_strings[0], date_strings[-1]),
            )
            logs = {r["date"]: (r["completed_count"] > 0) for r in cursor.fetchall()}
            
            history = [logs.get(ds, False) for ds in date_strings]
            completed_days = sum(history)
            week_rate = round((completed_days / 7) * 100, 1)
            streak_info = get_habit_streak(h["id"])

            results.append({
                "id": h["id"],
                "name": h["name"],
                "frequency": h["frequency"],
                "target_count": h["target_count"],
                "history": history,
                "completed_count": completed_days,
                "week_completion_rate": week_rate,
                "current_streak": streak_info["current_streak"],
                "longest_streak": streak_info["longest_streak"],
            })

    return {
        "dates": date_strings,
        "day_names": day_labels,
        "habits": results,
    }


def get_habit_metrics() -> Dict[str, Any]:
    """
    Computes top-level habit stats for dashboard display.
    """
    today_str = date.today().isoformat()
    habits = get_habits(active_only=True)
    total_active = len(habits)

    if total_active == 0:
        return {
            "total_active": 0,
            "completed_today": 0,
            "today_completion_rate": 0.0,
            "longest_current_streak": 0,
            "top_habit": "None",
        }

    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT COUNT(DISTINCT habit_id) as cnt
            FROM habit_logs
            WHERE date = ? AND completed_count > 0 AND habit_id IN (
                SELECT id FROM habits WHERE is_active = 1
            )
            """,
            (today_str,),
        )
        completed_today = cursor.fetchone()["cnt"]

    today_rate = round((completed_today / total_active) * 100, 1)

    # Compute streaks for all habits
    max_streak = 0
    top_habit_name = "None"
    for h in habits:
        streak_data = get_habit_streak(h["id"])
        if streak_data["current_streak"] > max_streak:
            max_streak = streak_data["current_streak"]
            top_habit_name = h["name"]

    return {
        "total_active": total_active,
        "completed_today": completed_today,
        "today_completion_rate": today_rate,
        "longest_current_streak": max_streak,
        "top_habit": top_habit_name,
    }


# --------------------------------------------------------------------------- #
# Streak Freeze & GitHub-Style Heatmap Engine
# --------------------------------------------------------------------------- #

def use_streak_freeze(habit_id: int, target_date: Optional[str] = None) -> bool:
    """
    Applies a streak freeze to shield a habit streak on a missed day (defaults to yesterday or today).
    Each user gets up to 2 streak freezes per month.
    """
    freeze_date = target_date or (date.today() - timedelta(days=1)).isoformat()
    now_iso = datetime.now().isoformat()
    current_month = freeze_date[:7]

    with db_session() as conn:
        cursor = conn.cursor()
        # Count freezes used this month
        cursor.execute(
            "SELECT COUNT(*) as cnt FROM streak_freezes WHERE habit_id = ? AND used_date LIKE ?",
            (habit_id, f"{current_month}%"),
        )
        month_count = cursor.fetchone()["cnt"]
        if month_count >= 2:
            return False  # Max 2 freezes per month reached

        cursor.execute(
            """
            INSERT OR IGNORE INTO streak_freezes (habit_id, used_date, created_at)
            VALUES (?, ?, ?)
            """,
            (habit_id, freeze_date, now_iso),
        )
    return True


def get_available_streak_freezes(habit_id: int) -> int:
    """Returns how many freezes are remaining this month (max 2)."""
    current_month = date.today().strftime("%Y-%m")
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT COUNT(*) as cnt FROM streak_freezes WHERE habit_id = ? AND used_date LIKE ?",
            (habit_id, f"{current_month}%"),
        )
        used = cursor.fetchone()["cnt"]
    return max(0, 2 - used)


def get_annual_heatmap_data(weeks: int = 16) -> List[Dict[str, Any]]:
    """
    Generates a GitHub-style activity matrix of completed habit check-ins
    over the past N weeks (defaults to 16 weeks / 112 days).
    Returns list of day dicts with:
      date, count, level (0 to 4), day_of_week (0=Mon, 6=Sun), week_index
    """
    today = date.today()
    # Align to end of current week (Sunday)
    days_since_monday = today.weekday()
    total_days = weeks * 7
    start_date = today - timedelta(days=total_days - (6 - days_since_monday))

    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT date, SUM(completed_count) as total_checks
            FROM habit_logs
            WHERE date >= ? AND completed_count > 0
            GROUP BY date
            """,
            (start_date.isoformat(),),
        )
        counts = {r["date"]: r["total_checks"] for r in cursor.fetchall()}

    grid = []
    curr = start_date
    day_idx = 0
    while curr <= today:
        ds = curr.isoformat()
        c = counts.get(ds, 0)
        # Intensity level (0: none, 1: 1, 2: 2, 3: 3-4, 4: 5+)
        if c == 0:
            level = 0
        elif c == 1:
            level = 1
        elif c == 2:
            level = 2
        elif c <= 4:
            level = 3
        else:
            level = 4

        grid.append({
            "date": ds,
            "day_name": curr.strftime("%a"),
            "day_of_week": curr.weekday(),
            "week_index": day_idx // 7,
            "count": c,
            "level": level,
        })
        curr += timedelta(days=1)
        day_idx += 1

    return grid


def check_all_habits_completed_today() -> bool:
    """Returns True if user has active habits and all are checked off today."""
    metrics = get_habit_metrics()
    return metrics["total_active"] > 0 and metrics["completed_today"] == metrics["total_active"]

