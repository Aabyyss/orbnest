"""
Forecast Service
Turns the recurring rules into a look-ahead: what is already scheduled to leave
the account in the next 30/60/90 days, and what that means for this month.

Only occurrences after today are counted — anything due up to today has already
been written as a real expense by ``materialise_due``, so there is no double
counting and no invented averages.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any, Dict, List

from services.recurring_service import list_rules, upcoming_occurrences


def build_forecast(days: int = 30, today: date | None = None) -> Dict[str, Any]:
    """Scheduled outflow for the window ``today+1 .. today+days``."""
    today = today or date.today()
    days = max(1, int(days))
    start = today + timedelta(days=1)
    end = today + timedelta(days=days)

    try:
        rules = [r for r in list_rules() if r.get("is_active")]
    except Exception:
        rules = []

    occurrences = upcoming_occurrences(start, end, rules)

    events: List[Dict[str, Any]] = []
    scheduled_expense = 0.0
    scheduled_tasks = 0
    month_remaining = 0.0

    for item in occurrences:
        rule = item["rule"]
        day: date = item["date"]
        if rule["kind"] == "expense":
            amount = float(rule["amount"] or 0)
            scheduled_expense += amount
            if (day.year, day.month) == (today.year, today.month):
                month_remaining += amount
            events.append(
                {
                    "date": day.isoformat(),
                    "title": rule["title"],
                    "kind": "expense",
                    "category": rule["category"] or "Other",
                    "amount": amount,
                }
            )
        else:
            scheduled_tasks += 1
            events.append(
                {
                    "date": day.isoformat(),
                    "title": rule["title"],
                    "kind": "task",
                    "category": rule.get("priority") or "Medium",
                    "amount": 0.0,
                }
            )

    events.sort(key=lambda e: e["date"])

    month_net_so_far = 0.0
    try:
        from services.expense_service import get_financial_summary

        month_net_so_far = float(get_financial_summary()["monthly_net"])
    except Exception:
        pass

    return {
        "days": days,
        "start": start.isoformat(),
        "end": end.isoformat(),
        "scheduled_expense": round(scheduled_expense, 2),
        "scheduled_tasks": scheduled_tasks,
        "month_remaining": round(month_remaining, 2),
        "month_net_so_far": round(month_net_so_far, 2),
        "projected_month_net": round(month_net_so_far - month_remaining, 2),
        "events": events,
    }
