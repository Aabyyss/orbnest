"""
Review Service
Two related "look back" features:

* spaced repetition (SM-2) for the flashcards documents already generate, so a
  deck becomes a short daily habit instead of a one-off read; and
* a weekly review: what moved, what stalled, where the money and the hours went.

Both are pure reads/small writes; nothing here touches the document text.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional

from database.connection import db_session

# quality -> label, used by the review buttons in the UI.
GRADES = (
    ("Again", 0),
    ("Hard", 3),
    ("Good", 4),
    ("Easy", 5),
)

MIN_EASE = 1.3
DEFAULT_EASE = 2.5


# --------------------------------------------------------------------------- #
# Spaced repetition (SM-2)
# --------------------------------------------------------------------------- #

def _today() -> str:
    return date.today().isoformat()


def due_cards(limit: int = 20) -> List[Dict[str, Any]]:
    """
    Cards that are due now.

    ``due_date IS NULL`` means the card was created before scheduling existed,
    or was just generated — it is treated as due immediately.
    """
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT f.id, f.document_id, f.front, f.back, f.page_number,
                   f.ease, f.interval_days, f.repetitions, f.due_date,
                   d.filename
            FROM document_flashcards f
            LEFT JOIN documents d ON d.id = f.document_id
            WHERE f.due_date IS NULL OR f.due_date <= ?
            ORDER BY COALESCE(f.due_date, '0000-00-00') ASC, f.id ASC
            LIMIT ?
            """,
            (_today(), int(limit)),
        ).fetchall()
    return [dict(r) for r in rows]


def due_count() -> int:
    with db_session() as conn:
        row = conn.execute(
            "SELECT COUNT(*) AS cnt FROM document_flashcards WHERE due_date IS NULL OR due_date <= ?",
            (_today(),),
        ).fetchone()
    return int(row["cnt"] or 0)


def card_stats() -> Dict[str, int]:
    with db_session() as conn:
        total = conn.execute("SELECT COUNT(*) AS c FROM document_flashcards").fetchone()["c"]
        learned = conn.execute(
            "SELECT COUNT(*) AS c FROM document_flashcards WHERE COALESCE(repetitions, 0) > 0"
        ).fetchone()["c"]
        reviewed_today = conn.execute(
            "SELECT COUNT(*) AS c FROM document_flashcards WHERE substr(last_reviewed, 1, 10) = ?",
            (_today(),),
        ).fetchone()["c"]
    return {
        "total": int(total or 0),
        "learned": int(learned or 0),
        "reviewed_today": int(reviewed_today or 0),
        "due": due_count(),
    }


def grade_card(card_id: int, quality: int) -> Optional[Dict[str, Any]]:
    """
    Applies one SM-2 answer (quality 0-5) and returns the new schedule.

    A quality below 3 means the card was forgotten: it starts over tomorrow.
    """
    quality = max(0, min(5, int(quality)))
    with db_session() as conn:
        row = conn.execute(
            "SELECT ease, interval_days, repetitions FROM document_flashcards WHERE id = ?",
            (card_id,),
        ).fetchone()
        if not row:
            return None

        ease = float(row["ease"] or DEFAULT_EASE)
        interval = int(row["interval_days"] or 0)
        repetitions = int(row["repetitions"] or 0)

        if quality < 3:
            repetitions = 0
            interval = 1
        else:
            repetitions += 1
            if repetitions == 1:
                interval = 1
            elif repetitions == 2:
                interval = 6
            else:
                interval = max(1, round(interval * ease))
            ease = ease + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
            ease = max(MIN_EASE, round(ease, 3))

        next_due = (date.today() + timedelta(days=interval)).isoformat()
        conn.execute(
            """
            UPDATE document_flashcards
            SET ease = ?, interval_days = ?, repetitions = ?, due_date = ?, last_reviewed = ?
            WHERE id = ?
            """,
            (ease, interval, repetitions, next_due, datetime.now().isoformat(), card_id),
        )
    return {
        "ease": ease,
        "interval_days": interval,
        "repetitions": repetitions,
        "due_date": next_due,
    }


# --------------------------------------------------------------------------- #
# Weekly review
# --------------------------------------------------------------------------- #

def build_weekly_review(end: Optional[date] = None) -> Dict[str, Any]:
    """A read-only summary of the seven days ending today (inclusive)."""
    end = end or date.today()
    start = end - timedelta(days=6)
    start_iso, end_iso = start.isoformat(), end.isoformat()

    with db_session() as conn:
        tasks_done = conn.execute(
            """
            SELECT COUNT(*) AS c FROM tasks
            WHERE status = 'Completed' AND substr(COALESCE(completed_at, due_date), 1, 10) BETWEEN ? AND ?
            """,
            (start_iso, end_iso),
        ).fetchone()["c"]
        tasks_added = conn.execute(
            "SELECT COUNT(*) AS c FROM tasks WHERE substr(created_at, 1, 10) BETWEEN ? AND ?",
            (start_iso, end_iso),
        ).fetchone()["c"]
        overdue_now = conn.execute(
            "SELECT COUNT(*) AS c FROM tasks WHERE archived_at IS NULL AND status != 'Completed' AND due_date < ?",
            (end_iso,),
        ).fetchone()["c"]

        focus_minutes = conn.execute(
            """
            SELECT COALESCE(SUM(duration_minutes), 0) AS m FROM study_sessions
            WHERE date BETWEEN ? AND ? AND session_type NOT IN ('Short Break', 'Long Break')
            """,
            (start_iso, end_iso),
        ).fetchone()["m"]
        sessions = conn.execute(
            "SELECT COUNT(*) AS c FROM study_sessions WHERE date BETWEEN ? AND ?",
            (start_iso, end_iso),
        ).fetchone()["c"]

        habit_logs = conn.execute(
            "SELECT COUNT(*) AS c FROM habit_logs WHERE date BETWEEN ? AND ? AND completed_count > 0",
            (start_iso, end_iso),
        ).fetchone()["c"]
        active_habits = conn.execute(
            "SELECT COUNT(*) AS c FROM habits WHERE is_active = 1"
        ).fetchone()["c"]

        income = conn.execute(
            "SELECT COALESCE(SUM(amount), 0) AS s FROM expenses WHERE type = 'Income' AND date BETWEEN ? AND ?",
            (start_iso, end_iso),
        ).fetchone()["s"]
        expense = conn.execute(
            "SELECT COALESCE(SUM(amount), 0) AS s FROM expenses WHERE type = 'Expense' AND date BETWEEN ? AND ?",
            (start_iso, end_iso),
        ).fetchone()["s"]

        top_categories = conn.execute(
            """
            SELECT category, SUM(amount) AS total FROM expenses
            WHERE type = 'Expense' AND date BETWEEN ? AND ?
            GROUP BY category ORDER BY total DESC LIMIT 3
            """,
            (start_iso, end_iso),
        ).fetchall()

        cards_reviewed = conn.execute(
            "SELECT COUNT(*) AS c FROM document_flashcards WHERE substr(last_reviewed, 1, 10) BETWEEN ? AND ?",
            (start_iso, end_iso),
        ).fetchone()["c"]

    possible_habit_checks = max(1, int(active_habits) * 7)
    return {
        "start": start_iso,
        "end": end_iso,
        "tasks_done": int(tasks_done or 0),
        "tasks_added": int(tasks_added or 0),
        "overdue_now": int(overdue_now or 0),
        "focus_minutes": int(focus_minutes or 0),
        "sessions": int(sessions or 0),
        "habit_checks": int(habit_logs or 0),
        "habit_rate": round(min(100.0, habit_logs / possible_habit_checks * 100), 0),
        "income": round(float(income or 0), 2),
        "expense": round(float(expense or 0), 2),
        "net": round(float(income or 0) - float(expense or 0), 2),
        "top_categories": [dict(r) for r in top_categories],
        "cards_reviewed": int(cards_reviewed or 0),
    }


def weekly_review_markdown(review: Dict[str, Any], currency: str = "PKR") -> str:
    """A portable Markdown copy of the review (Notion, Obsidian, email)."""
    symbol = "Rs." if currency.upper() == "PKR" else "$"
    lines = [
        f"# Weekly review · {review['start']} → {review['end']}",
        "",
        "## Delivery",
        f"- Tasks completed: **{review['tasks_done']}**",
        f"- Tasks added: **{review['tasks_added']}**",
        f"- Still overdue: **{review['overdue_now']}**",
        "",
        "## Focus",
        f"- Focus time: **{review['focus_minutes']} min** across {review['sessions']} session(s)",
        f"- Flashcards reviewed: **{review['cards_reviewed']}**",
        "",
        "## Routines",
        f"- Habit check-ins: **{review['habit_checks']}** ({int(review['habit_rate'])}% of possible)",
        "",
        "## Money",
        f"- Income: **{symbol} {review['income']:,.0f}**",
        f"- Expenses: **{symbol} {review['expense']:,.0f}**",
        f"- Net: **{symbol} {review['net']:,.0f}**",
    ]
    if review["top_categories"]:
        lines.append("- Top categories:")
        for row in review["top_categories"]:
            lines.append(f"  - {row['category']}: {symbol} {row['total']:,.0f}")
    lines.append("")
    lines.append("_Generated by Orbnest._")
    return "\n".join(lines)
