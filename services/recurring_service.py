"""
Recurring commitments: rent, salary, weekly reviews, daily standups.

There is no scheduler process, so rules are *materialised lazily*: whenever the
app asks for them (opening the app or the Today page), every occurrence that has
become due since the rule last ran is written once as a normal task or expense.
Everything downstream — dashboards, budgets, notifications — sees ordinary rows,
which is why nothing else in the app needed to change.
"""

from __future__ import annotations

import calendar
from datetime import date, datetime, timedelta
from typing import Any

from database.connection import db_session

KINDS = ("task", "expense")
FREQUENCIES = ("Daily", "Weekly", "Monthly")
MAX_CATCH_UP = 60  # never flood a database after months away


def _parse_iso(value: str) -> date:
    return datetime.strptime(value.strip(), "%Y-%m-%d").date()


def create_rule(
    kind: str,
    title: str,
    frequency: str = "Monthly",
    start_date: str | None = None,
    category: str = "",
    amount: float | None = None,
    priority: str = "Medium",
    weekday: int | None = None,
    day_of_month: int | None = None,
) -> int:
    """Creates a rule. Raises ValueError for anything unusable."""
    cleaned_kind = (kind or "").strip().lower()
    if cleaned_kind not in KINDS:
        raise ValueError(f"Kind must be one of {KINDS}.")

    cleaned_title = (title or "").strip()
    if not cleaned_title:
        raise ValueError("Recurring item needs a name.")

    cleaned_freq = (frequency or "").strip().capitalize()
    if cleaned_freq not in FREQUENCIES:
        raise ValueError(f"Frequency must be one of {FREQUENCIES}.")

    start = _parse_iso(start_date) if start_date else date.today()

    if cleaned_kind == "expense":
        if amount is None:
            raise ValueError("A recurring expense needs an amount.")
        amount = float(amount)
        if amount <= 0:
            raise ValueError("Amount must be greater than zero.")
    else:
        amount = None

    if cleaned_freq == "Weekly" and weekday is None:
        weekday = start.weekday()
    if cleaned_freq == "Monthly" and day_of_month is None:
        day_of_month = start.day

    if weekday is not None and not 0 <= int(weekday) <= 6:
        raise ValueError("Weekday must be between 0 (Monday) and 6 (Sunday).")
    if day_of_month is not None and not 1 <= int(day_of_month) <= 31:
        raise ValueError("Day of month must be between 1 and 31.")

    with db_session() as conn:
        cursor = conn.execute(
            """
            INSERT INTO recurring_rules
                (kind, title, category, amount, priority, frequency, weekday,
                 day_of_month, start_date, last_run, is_active, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, 1, ?)
            """,
            (
                cleaned_kind,
                cleaned_title,
                (category or "").strip(),
                amount,
                (priority or "Medium").strip().capitalize(),
                cleaned_freq,
                weekday,
                day_of_month,
                start.isoformat(),
                datetime.now().isoformat(),
            ),
        )
        return int(cursor.lastrowid)


def list_rules(active_only: bool = False) -> list[dict[str, Any]]:
    query = "SELECT * FROM recurring_rules"
    if active_only:
        query += " WHERE is_active = 1"
    query += " ORDER BY kind, title"
    try:
        with db_session() as conn:
            rows = conn.execute(query).fetchall()
    except Exception:
        return []  # table missing on a database that never migrated
    rules = []
    for row in rows:
        rule = dict(row)
        rule["next_occurrence"] = _next_occurrence(rule).isoformat()
        rules.append(rule)
    return rules


def delete_rule(rule_id: int) -> bool:
    with db_session() as conn:
        cursor = conn.execute("DELETE FROM recurring_rules WHERE id = ?", (rule_id,))
        return cursor.rowcount > 0


def set_rule_active(rule_id: int, is_active: bool) -> bool:
    with db_session() as conn:
        cursor = conn.execute(
            "UPDATE recurring_rules SET is_active = ? WHERE id = ?",
            (1 if is_active else 0, rule_id),
        )
        return cursor.rowcount > 0


def _month_day(year: int, month: int, day: int) -> date:
    """Clamps e.g. the 31st to the last day of a shorter month."""
    last = calendar.monthrange(year, month)[1]
    return date(year, month, min(day, last))


def _matches(rule: dict[str, Any], day: date) -> bool:
    """Does this rule fall on ``day``?"""
    start = _parse_iso(rule["start_date"])
    if day < start:
        return False
    freq = rule["frequency"]
    if freq == "Daily":
        return True
    if freq == "Weekly":
        return day.weekday() == int(rule["weekday"] if rule["weekday"] is not None else start.weekday())
    if freq == "Monthly":
        target = int(rule["day_of_month"] if rule["day_of_month"] is not None else start.day)
        return day.day == _month_day(day.year, day.month, target).day
    return False


def upcoming_occurrences(
    start: date, end: date, rules: list[dict[str, Any]] | None = None
) -> list[dict[str, Any]]:
    """
    Every occurrence of every active rule in ``start..end`` inclusive.

    Used by forecasting; it only reads the rules, it never writes tasks.
    """
    if rules is None:
        rules = [r for r in list_rules() if r.get("is_active")]
    found: list[dict[str, Any]] = []
    if end < start:
        return found
    day = start
    while day <= end:
        for rule in rules:
            try:
                if _matches(rule, day):
                    found.append({"date": day, "rule": rule})
            except Exception:
                continue
        day += timedelta(days=1)
    return found


def _next_occurrence(rule: dict[str, Any], today: date | None = None) -> date:
    today = today or date.today()
    start = _parse_iso(rule["start_date"])
    cursor = max(start, today)
    for _ in range(400):  # a daily rule is found immediately; this bounds monthly ones
        if _matches(rule, cursor):
            return cursor
        cursor += timedelta(days=1)
    return cursor


def _occurrences_between(rule: dict[str, Any], after: date, until: date) -> list[date]:
    """Days matching the rule with ``after < day <= until``."""
    start = _parse_iso(rule["start_date"])
    cursor = max(start, after + timedelta(days=1))
    found: list[date] = []
    while cursor <= until and len(found) < MAX_CATCH_UP:
        if _matches(rule, cursor):
            found.append(cursor)
        cursor += timedelta(days=1)
    return found


def _materialise_one(rule: dict[str, Any], day: date) -> None:
    """Writes one occurrence as a real task or expense."""
    from services.expense_service import add_transaction
    from services.task_service import create_task

    if rule["kind"] == "task":
        create_task(
            title=rule["title"],
            priority=rule["priority"] or "Medium",
            due_date=day.isoformat(),
            description="Recurring commitment",
        )
    else:
        add_transaction(
            trans_type="Expense",
            category=rule["category"] or "Other",
            amount=float(rule["amount"] or 0),
            date_str=day.isoformat(),
            description=f"Recurring: {rule['title']}",
        )


def materialise_due(today: date | None = None) -> dict[str, int]:
    """
    Creates every missed occurrence up to today.

    Returns ``{"tasks": n, "expenses": m, "rules": k}``. Safe to call often: a
    rule records ``last_run`` so an occurrence can never be written twice.
    """
    today = today or date.today()
    created = {"tasks": 0, "expenses": 0, "rules": 0}

    try:
        rules = list_rules(active_only=True)
    except Exception:
        return created

    for rule in rules:
        try:
            last_run = _parse_iso(rule["last_run"]) if rule.get("last_run") else _parse_iso(rule["start_date"]) - timedelta(days=1)
            occurrences = _occurrences_between(rule, last_run, today)
            if not occurrences:
                continue
            for day in occurrences:
                _materialise_one(rule, day)
                created["tasks" if rule["kind"] == "task" else "expenses"] += 1
            with db_session() as conn:
                conn.execute(
                    "UPDATE recurring_rules SET last_run = ? WHERE id = ?",
                    (occurrences[-1].isoformat(), rule["id"]),
                )
            created["rules"] += 1
        except Exception:
            # One bad rule must never stop the app from opening.
            continue

    return created


def due_today(today: date | None = None) -> list[dict[str, Any]]:
    """Active rules whose next occurrence is today (for the Today page)."""
    today = today or date.today()
    due = []
    for rule in list_rules(active_only=True):
        try:
            if _next_occurrence(rule, today) == today:
                due.append(rule)
        except Exception:
            continue
    return due
