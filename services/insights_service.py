"""
Cross-module patterns ("what actually predicts a good day").

Only an app that already holds focus sessions, habits, spending and hydration in
one place can answer this, and it is the reason the data model is shared. The
module compares days with and without a behaviour and reports the difference —
plainly worded, never as causation, and only when there is enough data to say
anything at all.

Rules of honesty:
  * at least ``MIN_DAYS`` days of history in the window;
  * at least ``MIN_GROUP`` days on each side of a comparison;
  * differences below ``MIN_GAP`` are suppressed as noise.
"""

from __future__ import annotations

from datetime import date, timedelta
from statistics import fmean
from typing import Any, Dict, List, Optional

from database.connection import db_session

MIN_DAYS = 14
MIN_GROUP = 3
MIN_GAP = 0.5


def daily_series(days: int = 56, today: Optional[date] = None) -> List[Dict[str, Any]]:
    """Per-day totals for the window, oldest first, empty days included."""
    today = today or date.today()
    days = max(int(days), 7)
    start = today - timedelta(days=days - 1)
    start_iso, end_iso = start.isoformat(), today.isoformat()

    with db_session() as conn:
        focus = {
            str(row["day"]): int(row["m"] or 0)
            for row in conn.execute(
                "SELECT date AS day, COALESCE(SUM(duration_minutes), 0) AS m FROM study_sessions "
                "WHERE date BETWEEN ? AND ? AND session_type NOT IN ('Short Break', 'Long Break') "
                "GROUP BY day",
                (start_iso, end_iso),
            ).fetchall()
        }
        tasks = {
            str(row["day"]): int(row["c"] or 0)
            for row in conn.execute(
                """
                SELECT substr(COALESCE(completed_at, due_date), 1, 10) AS day, COUNT(*) AS c
                FROM tasks WHERE status = 'Completed'
                  AND substr(COALESCE(completed_at, due_date), 1, 10) BETWEEN ? AND ?
                GROUP BY day
                """,
                (start_iso, end_iso),
            ).fetchall()
        }
        habits = {
            str(row["day"]): int(row["c"] or 0)
            for row in conn.execute(
                "SELECT date AS day, COUNT(*) AS c FROM habit_logs "
                "WHERE date BETWEEN ? AND ? AND completed_count > 0 GROUP BY day",
                (start_iso, end_iso),
            ).fetchall()
        }
        spend = {
            str(row["day"]): float(row["s"] or 0)
            for row in conn.execute(
                "SELECT date AS day, COALESCE(SUM(amount), 0) AS s FROM expenses "
                "WHERE type = 'Expense' AND date BETWEEN ? AND ? GROUP BY day",
                (start_iso, end_iso),
            ).fetchall()
        }
        water = {
            str(row["day"]): int(row["m"] or 0)
            for row in conn.execute(
                "SELECT date AS day, COALESCE(SUM(amount_ml), 0) AS m FROM hydration_logs "
                "WHERE date BETWEEN ? AND ? GROUP BY day",
                (start_iso, end_iso),
            ).fetchall()
        }

    try:
        from services import hydration_service

        water_goal = hydration_service.get_settings()["goal_ml"]
    except Exception:
        water_goal = 2000

    series = []
    cursor = start
    while cursor <= today:
        iso = cursor.isoformat()
        series.append(
            {
                "date": iso,
                "focus": focus.get(iso, 0),
                "tasks": tasks.get(iso, 0),
                "habits": habits.get(iso, 0),
                "spend": spend.get(iso, 0.0),
                "water": water.get(iso, 0),
                "water_met": water.get(iso, 0) >= water_goal,
            }
        )
        cursor += timedelta(days=1)
    return series


def _split(series: List[Dict[str, Any]], predicate):
    yes = [item for item in series if predicate(item)]
    no = [item for item in series if not predicate(item)]
    return yes, no


def _money(value: float) -> str:
    return f"{value:,.0f}"


def patterns(days: int = 56, today: Optional[date] = None) -> List[Dict[str, Any]]:
    """A short list of concrete observations, strongest first."""
    series = daily_series(days, today)
    active_days = [item for item in series if item["focus"] or item["tasks"] or item["habits"] or item["spend"]]
    if len(active_days) < MIN_DAYS:
        return []

    found: List[Dict[str, Any]] = []

    # 1. Focus days and habit discipline.
    focus_days, quiet_days = _split(series, lambda item: item["focus"] > 0)
    if len(focus_days) >= MIN_GROUP and len(quiet_days) >= MIN_GROUP:
        with_focus = fmean(item["habits"] for item in focus_days)
        without = fmean(item["habits"] for item in quiet_days)
        gap = with_focus - without
        if abs(gap) >= MIN_GAP:
            direction = "more" if gap > 0 else "fewer"
            found.append(
                {
                    "key": "focus_habits",
                    "icon": "🎯",
                    "title": "Focus days carry your routines",
                    "detail": (
                        f"On days you logged focus time you completed {with_focus:.1f} habits on average, "
                        f"versus {without:.1f} on other days — {abs(gap):.1f} {direction} per day."
                    ),
                    "strength": abs(gap),
                }
            )

    # 2. Focus days and spending.
    spend_focus = [item for item in focus_days if item["spend"] > 0]
    spend_quiet = [item for item in quiet_days if item["spend"] > 0]
    if len(spend_focus) >= MIN_GROUP and len(spend_quiet) >= MIN_GROUP:
        busy = fmean(item["spend"] for item in spend_focus)
        calm = fmean(item["spend"] for item in spend_quiet)
        if calm > 0:
            ratio = busy / calm
            if ratio <= 0.75 or ratio >= 1.33:
                cheaper = ratio < 1
                found.append(
                    {
                        "key": "focus_spend",
                        "icon": "💰",
                        "title": "Spending shifts on focused days",
                        "detail": (
                            f"You spend {_money(busy)} on days with focus sessions and {_money(calm)} on days "
                            f"without — {'less' if cheaper else 'more'} when you are deep in work."
                        ),
                        "strength": abs(ratio - 1),
                    }
                )

    # 3. Hydration days and focus.
    hydrated_days, dry_days = _split(series, lambda item: item["water_met"])
    if len(hydrated_days) >= MIN_GROUP and len(dry_days) >= MIN_GROUP:
        hydrated_focus = fmean(item["focus"] for item in hydrated_days)
        dry_focus = fmean(item["focus"] for item in dry_days)
        if abs(hydrated_focus - dry_focus) >= 10:
            found.append(
                {
                    "key": "water_focus",
                    "icon": "💧",
                    "title": "Water days look different",
                    "detail": (
                        f"Days you hit your water goal average {hydrated_focus:.0f} focus minutes, "
                        f"compared with {dry_focus:.0f} otherwise."
                    ),
                    "strength": abs(hydrated_focus - dry_focus) / 10,
                }
            )

    # 4. Best weekday for focus.
    by_weekday: Dict[int, List[int]] = {}
    for item in series:
        if item["focus"]:
            by_weekday.setdefault(date.fromisoformat(item["date"]).weekday(), []).append(item["focus"])
    if len(by_weekday) >= 3:
        averages = {day: fmean(values) for day, values in by_weekday.items() if len(values) >= 2}
        if len(averages) >= 3:
            best = max(averages, key=averages.get)
            worst = min(averages, key=averages.get)
            if averages[best] - averages[worst] >= 15:
                names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
                found.append(
                    {
                        "key": "weekday_focus",
                        "icon": "📅",
                        "title": f"{names[best]} is your strongest day",
                        "detail": (
                            f"{averages[best]:.0f} focus minutes on average, versus "
                            f"{averages[worst]:.0f} on {names[worst]}s."
                        ),
                        "strength": (averages[best] - averages[worst]) / 15,
                    }
                )

    found.sort(key=lambda item: item["strength"], reverse=True)
    return found[:3]
