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


def build_monthly_review(month: Optional[str] = None) -> Dict[str, Any]:
    """
    A calendar-month summary (defaults to the current month, up to today).

    Deliberately the same shape as the weekly review plus hydration and a
    per-day series, so the HTML report is one small renderer.
    """
    today = date.today()
    if month:
        try:
            year, month_number = (int(part) for part in month.split("-")[:2])
            start = date(year, month_number, 1)
        except (TypeError, ValueError):
            raise ValueError("Month must look like 2026-12.") from None
    else:
        start = today.replace(day=1)
    # Last day of the month, but never beyond today for the current month.
    next_month = date(start.year + (start.month // 12), (start.month % 12) + 1, 1)
    end = min(next_month - timedelta(days=1), today)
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
        focus_minutes = conn.execute(
            """
            SELECT COALESCE(SUM(duration_minutes), 0) AS m FROM study_sessions
            WHERE date BETWEEN ? AND ? AND session_type NOT IN ('Short Break', 'Long Break')
            """,
            (start_iso, end_iso),
        ).fetchone()["m"]
        sessions = conn.execute(
            "SELECT COUNT(*) AS c FROM study_sessions WHERE date BETWEEN ? AND ? AND session_type NOT IN ('Short Break', 'Long Break')",
            (start_iso, end_iso),
        ).fetchone()["c"]
        habit_checks = conn.execute(
            "SELECT COUNT(*) AS c FROM habit_logs WHERE date BETWEEN ? AND ? AND completed_count > 0",
            (start_iso, end_iso),
        ).fetchone()["c"]
        active_habits = conn.execute("SELECT COUNT(*) AS c FROM habits WHERE is_active = 1").fetchone()["c"]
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
            GROUP BY category ORDER BY total DESC LIMIT 5
            """,
            (start_iso, end_iso),
        ).fetchall()
        cards_reviewed = conn.execute(
            "SELECT COUNT(*) AS c FROM document_flashcards WHERE substr(last_reviewed, 1, 10) BETWEEN ? AND ?",
            (start_iso, end_iso),
        ).fetchone()["c"]
        water_total = conn.execute(
            "SELECT COALESCE(SUM(amount_ml), 0) AS m FROM hydration_logs WHERE date BETWEEN ? AND ?",
            (start_iso, end_iso),
        ).fetchone()["m"]
        water_rows = conn.execute(
            "SELECT date, COALESCE(SUM(amount_ml), 0) AS m FROM hydration_logs "
            "WHERE date BETWEEN ? AND ? GROUP BY date",
            (start_iso, end_iso),
        ).fetchall()
        daily_tasks = conn.execute(
            """
            SELECT substr(COALESCE(completed_at, due_date), 1, 10) AS day, COUNT(*) AS c
            FROM tasks WHERE status = 'Completed'
              AND substr(COALESCE(completed_at, due_date), 1, 10) BETWEEN ? AND ?
            GROUP BY day
            """,
            (start_iso, end_iso),
        ).fetchall()
        daily_focus = conn.execute(
            "SELECT date AS day, COALESCE(SUM(duration_minutes), 0) AS m FROM study_sessions "
            "WHERE date BETWEEN ? AND ? GROUP BY day",
            (start_iso, end_iso),
        ).fetchall()
        daily_spend = conn.execute(
            "SELECT date AS day, COALESCE(SUM(amount), 0) AS s FROM expenses "
            "WHERE type = 'Expense' AND date BETWEEN ? AND ? GROUP BY day",
            (start_iso, end_iso),
        ).fetchall()

    try:
        from services import hydration_service as hydration

        water_goal = hydration.get_settings()["goal_ml"]
    except Exception:
        water_goal = 2000

    days = max((end - start).days + 1, 1)
    possible_habit_checks = max(1, int(active_habits) * days)
    water_by_day = {str(row["date"]): int(row["m"] or 0) for row in water_rows}
    tasks_by_day = {str(row["day"]): int(row["c"] or 0) for row in daily_tasks}
    focus_by_day = {str(row["day"]): int(row["m"] or 0) for row in daily_focus}
    spend_by_day = {str(row["day"]): float(row["s"] or 0) for row in daily_spend}

    series = []
    cursor = start
    while cursor <= end:
        iso = cursor.isoformat()
        series.append(
            {
                "date": iso,
                "tasks": tasks_by_day.get(iso, 0),
                "focus": focus_by_day.get(iso, 0),
                "spend": round(spend_by_day.get(iso, 0.0), 2),
                "water": water_by_day.get(iso, 0),
            }
        )
        cursor += timedelta(days=1)

    income_value = round(float(income or 0), 2)
    expense_value = round(float(expense or 0), 2)
    return {
        "month": start.strftime("%Y-%m"),
        "label": start.strftime("%B %Y"),
        "start": start_iso,
        "end": end_iso,
        "days": days,
        "tasks_done": int(tasks_done or 0),
        "tasks_added": int(tasks_added or 0),
        "focus_minutes": int(focus_minutes or 0),
        "sessions": int(sessions or 0),
        "habit_checks": int(habit_checks or 0),
        "habit_rate": round(min(100.0, habit_checks / possible_habit_checks * 100), 0),
        "income": income_value,
        "expense": expense_value,
        "net": round(income_value - expense_value, 2),
        "savings_rate": round((income_value - expense_value) / income_value * 100, 0) if income_value else 0,
        "top_categories": [dict(row) for row in top_categories],
        "cards_reviewed": int(cards_reviewed or 0),
        "water_total_ml": int(water_total or 0),
        "water_goal_ml": int(water_goal),
        "water_days_met": sum(1 for item in series if item["water"] >= int(water_goal)),
        "series": series,
    }


def monthly_report_html(review: Dict[str, Any], currency: str = "PKR") -> str:
    """A self-contained, printable month-in-review page (no network assets)."""
    from html import escape

    def money(value: float) -> str:
        symbol = "Rs." if currency.upper() == "PKR" else "$"
        return f"{symbol} {value:,.0f}"

    peak_focus = max([item["focus"] for item in review["series"]] or [0]) or 1
    rows = "".join(
        f"<tr><td>{escape(item['date'])}</td><td>{item['tasks']}</td>"
        f"<td>{item['focus']} min</td><td>{money(item['spend'])}</td>"
        f"<td>{item['water']} ml</td></tr>"
        for item in review["series"]
    )
    bars = "".join(
        f"<div class='bar' title=\"{escape(item['date'])}: {item['focus']} min\">"
        f"<span style='height:{max(3, round(item['focus'] / peak_focus * 100))}%'></span></div>"
        for item in review["series"]
    )
    categories = "".join(
        f"<tr><td>{escape(row['category'])}</td><td>{money(row['total'])}</td></tr>"
        for row in review["top_categories"]
    ) or "<tr><td colspan='2'>No spending recorded.</td></tr>"

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Orbnest · {escape(review['label'])} report</title>
<style>
  :root {{ color-scheme: light; }}
  body {{ font-family: 'Segoe UI', system-ui, sans-serif; background: #f7f3ec; color: #2d2418;
         margin: 0; padding: 40px 24px; }}
  .sheet {{ max-width: 880px; margin: 0 auto; background: #fffdf9; border-radius: 24px;
            padding: 40px; box-shadow: 0 18px 40px -24px rgba(80, 60, 40, .35); }}
  h1 {{ margin: 0 0 4px; font-size: 30px; letter-spacing: -.02em; }}
  .muted {{ color: #7a6a58; font-size: 13px; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px; margin: 28px 0; }}
  .card {{ background: #f3ecdf; border-radius: 16px; padding: 16px; }}
  .card b {{ display: block; font-size: 22px; margin-top: 6px; }}
  .label {{ font-size: 11px; text-transform: uppercase; letter-spacing: .12em; color: #8a7964; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; margin-top: 8px; }}
  th, td {{ text-align: left; padding: 7px 8px; border-bottom: 1px solid #ece2d2; }}
  th {{ color: #8a7964; font-weight: 600; text-transform: uppercase; font-size: 10.5px; letter-spacing: .1em; }}
  .bars {{ display: flex; align-items: flex-end; gap: 3px; height: 90px; margin: 18px 0 6px; }}
  .bar {{ flex: 1; background: #ece2d2; border-radius: 4px; display: flex; align-items: flex-end; }}
  .bar span {{ display: block; width: 100%; background: #a98cc9; border-radius: 4px; }}
  h2 {{ font-size: 15px; margin: 30px 0 4px; text-transform: uppercase; letter-spacing: .1em; color: #6b5b49; }}
  footer {{ margin-top: 32px; font-size: 12px; color: #8a7964; }}
  @media print {{ body {{ background: #fff; padding: 0; }} .sheet {{ box-shadow: none; }} }}
</style>
</head>
<body>
  <div class="sheet">
    <h1>Monthly review · {escape(review['label'])}</h1>
    <div class="muted">{escape(review['start'])} → {escape(review['end'])} · {review['days']} day(s) · Orbnest</div>

    <div class="grid">
      <div class="card"><div class="label">Tasks done</div><b>{review['tasks_done']}</b><div class="muted">{review['tasks_added']} added</div></div>
      <div class="card"><div class="label">Focus</div><b>{review['focus_minutes']} min</b><div class="muted">{review['sessions']} sessions</div></div>
      <div class="card"><div class="label">Habit coverage</div><b>{int(review['habit_rate'])}%</b><div class="muted">{review['habit_checks']} check-ins</div></div>
      <div class="card"><div class="label">Net</div><b>{money(review['net'])}</b><div class="muted">{review['savings_rate']}% savings rate</div></div>
      <div class="card"><div class="label">Water</div><b>{review['water_total_ml'] / 1000:.1f} L</b><div class="muted">{review['water_days_met']} day(s) at goal</div></div>
      <div class="card"><div class="label">Cards reviewed</div><b>{review['cards_reviewed']}</b><div class="muted">spaced repetition</div></div>
    </div>

    <h2>Focus per day</h2>
    <div class="bars">{bars}</div>
    <div class="muted">Heights are relative to the best day this month.</div>

    <h2>Money</h2>
    <table>
      <tr><th>Income</th><td>{money(review['income'])}</td></tr>
      <tr><th>Spending</th><td>{money(review['expense'])}</td></tr>
      <tr><th>Net</th><td>{money(review['net'])}</td></tr>
    </table>
    <table>
      <tr><th>Top category</th><th>Total</th></tr>
      {categories}
    </table>

    <h2>Daily detail</h2>
    <table>
      <tr><th>Date</th><th>Tasks</th><th>Focus</th><th>Spent</th><th>Water</th></tr>
      {rows}
    </table>

    <footer>Generated by Orbnest. Print this page to keep a PDF copy.</footer>
  </div>
</body>
</html>"""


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
