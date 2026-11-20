"""
The day in one place: tasks, habits, focus targets, recurring items and budgets,
plus an ``.ics`` export so the same agenda can live in a phone or desktop calendar.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any

from services.expense_service import format_currency, get_budget_status
from services.habit_service import get_habits, get_weekly_matrix
from services.task_service import get_all_tasks, get_overdue_tasks


def _habit_status() -> list[dict[str, Any]]:
    """Active habits with their done/pending state for today."""
    try:
        matrix = get_weekly_matrix()
        rows = matrix.get("habits", [])
    except Exception:
        rows = []
    pending = []
    for habit in rows:
        history = habit.get("history") or []
        done = bool(history[-1]) if history else False
        pending.append(
            {
                "id": habit.get("id"),
                "name": habit.get("name", "Habit"),
                "done": done,
                "streak": habit.get("current_streak", 0),
            }
        )
    return pending


def _study_summary() -> dict[str, Any]:
    try:
        from services.study_service import get_pace_summary, get_study_metrics

        metrics = get_study_metrics()
        pace = get_pace_summary()
    except Exception:
        return {"available": False}
    return {
        "available": True,
        "today_minutes": metrics.get("today_minutes", 0),
        "goal_minutes": metrics.get("daily_goal_minutes", 0),
        "goal_met": metrics.get("today_goal_met", False),
        "streak": metrics.get("current_streak", 0),
        "pace": pace,
    }


def build_today_agenda(today: date | None = None) -> dict[str, Any]:
    """Everything that deserves attention today, already sorted."""
    today = today or date.today()
    today_iso = today.isoformat()
    tomorrow_iso = (today + timedelta(days=1)).isoformat()

    tasks = []
    try:
        tasks = get_all_tasks()
    except Exception:
        tasks = []
    open_tasks = [t for t in tasks if t.get("status") != "Completed"]
    overdue = [t for t in open_tasks if t.get("due_date", "") < today_iso]
    due_today = [t for t in open_tasks if t.get("due_date") == today_iso]
    due_tomorrow = [t for t in open_tasks if t.get("due_date") == tomorrow_iso]

    budgets = []
    try:
        for row in get_budget_status():
            if row["budget"] > 0 and (row["is_exceeded"] or row["is_warning"]):
                budgets.append(row)
    except Exception:
        budgets = []

    habits = _habit_status()

    return {
        "date": today_iso,
        "overdue_tasks": overdue,
        "due_today_tasks": due_today,
        "due_tomorrow_tasks": due_tomorrow,
        "habits": habits,
        "habits_pending": [h for h in habits if not h["done"]],
        "study": _study_summary(),
        "budget_alerts": budgets,
        "counts": {
            "overdue": len(overdue),
            "due_today": len(due_today),
            "due_tomorrow": len(due_tomorrow),
            "habits_pending": len([h for h in habits if not h["done"]]),
            "budget_alerts": len(budgets),
        },
    }


# --------------------------------------------------------------------------- #
# Calendar export (.ics)
# --------------------------------------------------------------------------- #

def _ics_escape(text: str) -> str:
    return (
        str(text or "")
        .replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\n", "\\n")
    )


def _ics_fold(line: str) -> str:
    """RFC 5545 asks for lines no longer than 75 octets."""
    if len(line) <= 73:
        return line
    chunks = [line[:73]]
    rest = line[73:]
    while rest:
        chunks.append(" " + rest[:72])
        rest = rest[72:]
    return "\r\n".join(chunks)


def _event(uid: str, day: date, summary: str, description: str = "") -> list[str]:
    stamp = datetime.now().strftime("%Y%m%dT%H%M%S")
    day_stamp = day.strftime("%Y%m%d")
    lines = [
        "BEGIN:VEVENT",
        f"UID:{uid}@orbnest",
        f"DTSTAMP:{stamp}Z",
        f"DTSTART;VALUE=DATE:{day_stamp}",
        f"DTEND;VALUE=DATE:{(day + timedelta(days=1)).strftime('%Y%m%d')}",
        f"SUMMARY:{_ics_escape(summary)}",
    ]
    if description:
        lines.append(f"DESCRIPTION:{_ics_escape(description)}")
    lines.append("END:VEVENT")
    return lines


def build_calendar_ics(today: date | None = None) -> str:
    """A calendar with open task deadlines, study deadlines and recurring items."""
    today = today or date.today()
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Orbnest//Command Center//EN",
        "CALSCALE:GREGORIAN",
        "X-WR-CALNAME:Orbnest",
    ]

    try:
        tasks = [t for t in get_all_tasks() if t.get("status") != "Completed"]
    except Exception:
        tasks = []
    for task in tasks:
        try:
            due = datetime.strptime(task["due_date"], "%Y-%m-%d").date()
        except (KeyError, TypeError, ValueError):
            continue
        lines += _event(
            f"task-{task['id']}",
            due,
            f"[{task['priority']}] {task['title']}",
            task.get("description", ""),
        )

    try:
        from services.study_service import get_study_targets

        for target in get_study_targets():
            try:
                deadline = datetime.strptime(target["target_date"], "%Y-%m-%d").date()
            except (KeyError, TypeError, ValueError):
                continue
            remaining = target.get("remaining_minutes", 0)
            lines += _event(
                f"study-{target['subject']}",
                deadline,
                f"Study deadline: {target['subject']}",
                f"{remaining} minutes still needed",
            )
    except Exception:
        pass

    try:
        from services.recurring_service import list_rules

        for rule in list_rules(active_only=True):
            try:
                when = datetime.strptime(rule["next_occurrence"], "%Y-%m-%d").date()
            except (KeyError, TypeError, ValueError):
                continue
            summary = f"Recurring: {rule['title']}"
            if rule["kind"] == "expense" and rule.get("amount"):
                summary += f" ({format_currency(float(rule['amount']))})"
            lines += _event(f"recurring-{rule['id']}", when, summary, rule.get("category", ""))
    except Exception:
        pass

    lines.append("END:VCALENDAR")
    return "\r\n".join(_ics_fold(line) for line in lines) + "\r\n"
