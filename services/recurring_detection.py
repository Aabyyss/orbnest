"""
Spot repeated transactions and offer to make them recurring bills.

A subscription looks the same every month but nothing in the data says so. This
module groups expenses that share a description, checks that the gaps between
them look like a cadence (weekly or monthly), and returns a candidate the UI can
turn into a real recurring rule with one click.

Detection is conservative on purpose: three or more sightings, a consistent
cadence, and amounts within a quarter of the median. A noisy guess that creates
a phantom bill is worse than missing one.
"""

from __future__ import annotations

import re
import statistics
from datetime import date, timedelta
from typing import Any, Dict, List, Optional

from database.connection import db_session

MIN_OCCURRENCES = 3
AMOUNT_TOLERANCE = 0.25
CADENCES = {
    "Weekly": (6, 8),
    "Monthly": (25, 35),
}

#: Words that describe the act of paying rather than what was paid for.
_NOISE = {
    "payment", "payments", "purchase", "pos", "card", "debit", "credit",
    "monthly", "subscription", "subs", "bill", "bills", "auto", "transfer",
    "online", "charge", "paid", "fee", "service",
}


def _key(description: str) -> str:
    words = re.findall(r"[a-z0-9]+", (description or "").lower())
    kept = [word for word in words if word not in _NOISE and not word.isdigit()]
    return " ".join(kept[:3])


def _cadence(gaps: List[int]) -> Optional[str]:
    if not gaps:
        return None
    median = statistics.median(gaps)
    for name, (low, high) in CADENCES.items():
        if low <= median <= high:
            return name
    return None


def _next_occurrence(day: date, frequency: str) -> date:
    if frequency == "Weekly":
        return day + timedelta(days=7)
    month = day.month + 1
    year = day.year + (month > 12)
    month = month - 12 if month > 12 else month
    # Clamp 31st of a short month to its last day.
    for candidate in (31, 30, 29, 28):
        try:
            return date(year, month, min(day.day, candidate))
        except ValueError:
            continue
    return date(year, month, 28)


def detect_recurring(months: int = 6, min_occurrences: int = MIN_OCCURRENCES) -> List[Dict[str, Any]]:
    """Candidates ordered by how often they recur, ignoring ones already tracked."""
    start = date.today() - timedelta(days=max(2, months) * 31)
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT description, category, amount, date FROM expenses
            WHERE type = 'Expense' AND date >= ?
            ORDER BY date
            """,
            (start.isoformat(),),
        ).fetchall()
        tracked = {
            (str(rule[0]).strip().lower(), str(rule[1] or "").strip().lower())
            for rule in conn.execute(
                "SELECT title, category FROM recurring_rules WHERE is_active = 1 AND kind = 'expense'"
            ).fetchall()
        }

    groups: Dict[str, List[Any]] = {}
    for row in rows:
        key = _key(row["description"])
        if not key:
            continue
        groups.setdefault(key, []).append(row)

    candidates: List[Dict[str, Any]] = []
    for key, items in groups.items():
        if len(items) < int(min_occurrences):
            continue
        amounts = [float(item["amount"]) for item in items]
        median_amount = statistics.median(amounts)
        consistent = all(abs(value - median_amount) <= median_amount * AMOUNT_TOLERANCE for value in amounts)
        if not consistent or median_amount <= 0:
            continue

        dates = sorted({str(item["date"]) for item in items})
        gaps = [
            (date.fromisoformat(dates[index]) - date.fromisoformat(dates[index - 1])).days
            for index in range(1, len(dates))
        ]
        gaps = [gap for gap in gaps if gap > 0]
        frequency = _cadence(gaps)
        if not frequency:
            continue

        title = str(items[-1]["description"]).strip()[:60] or key.title()
        category = items[-1]["category"] or "Other"
        if (title.lower(), str(category).lower()) in tracked:
            continue

        last = date.fromisoformat(dates[-1])
        next_due = _next_occurrence(last, frequency)
        candidates.append(
            {
                "title": title,
                "category": category,
                "amount": round(median_amount, 2),
                "occurrences": len(dates),
                "frequency": frequency,
                "day_of_month": last.day,
                "weekday": last.weekday(),
                "last_date": last.isoformat(),
                "next_due": next_due.isoformat(),
                "key": key,
            }
        )

    candidates.sort(key=lambda item: (item["occurrences"], item["amount"]), reverse=True)
    return candidates


def track_as_rule(candidate: Dict[str, Any]) -> int:
    """Creates an active recurring expense from a detection candidate."""
    from services.recurring_service import create_rule

    return create_rule(
        "expense",
        candidate["title"],
        frequency=candidate["frequency"],
        start_date=candidate["next_due"],
        category=candidate.get("category", ""),
        amount=candidate["amount"],
        day_of_month=candidate.get("day_of_month"),
        weekday=candidate.get("weekday"),
    )
