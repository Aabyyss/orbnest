"""
Natural-language quick capture.

One line, typed anywhere in the sidebar, becomes the right record:

    spent 1,400 on groceries        -> Expense, Food & Dining, today
    income 5,000 salary             -> Income, Salary
    task pay rent tomorrow !urgent  -> Task due tomorrow, Urgent
    water 300                       -> 300 ml in the water log
    focus 45 math                   -> 45-minute focus session

The parser is deterministic on purpose: the same sentence always produces the
same record, it works with no AI provider configured, and it is cheap enough to
run while the user types. ``parse`` never writes; ``commit`` does, so the UI can
show a preview and let the user confirm.
"""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from typing import Any, Dict, Optional, Tuple

WEEKDAYS = {
    "monday": 0,
    "mon": 0,
    "tuesday": 1,
    "tue": 1,
    "tues": 1,
    "wednesday": 2,
    "wed": 2,
    "thursday": 3,
    "thu": 3,
    "thur": 3,
    "thurs": 3,
    "friday": 4,
    "fri": 4,
    "saturday": 5,
    "sat": 5,
    "sunday": 6,
    "sun": 6,
}

PRIORITY_WORDS = {"urgent": "Urgent", "asap": "Urgent", "high": "High", "low": "Low"}

_AMOUNT = re.compile(r"(?:rs\.?|pkr|\$)?\s*(\d[\d,]*(?:\.\d+)?)")
_ISO_DATE = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")
_ML = re.compile(r"(\d{2,4})\s*(?:ml|millilit(?:er|re)s?)", re.IGNORECASE)

KIND_LABELS = {
    "task": "Task",
    "expense": "Expense",
    "income": "Income",
    "water": "Water",
    "focus": "Focus session",
}


class CaptureError(ValueError):
    """The sentence could not be understood."""


# --------------------------------------------------------------------------- #
# Parsing helpers
# --------------------------------------------------------------------------- #

def _amount(text: str) -> Optional[float]:
    match = _AMOUNT.search(text)
    if not match:
        return None
    try:
        return float(match.group(1).replace(",", ""))
    except ValueError:
        return None


def _parse_when(text: str, today: date) -> Tuple[date, str, str]:
    """(date, remaining text, human label) — understands a handful of phrases."""
    lowered = text.lower()

    iso = _ISO_DATE.search(text)
    if iso:
        try:
            when = date.fromisoformat(iso.group(1))
            return when, text.replace(iso.group(1), " "), when.isoformat()
        except ValueError:
            pass

    if "day after tomorrow" in lowered:
        when = today + timedelta(days=2)
        return when, re.sub(r"day after tomorrow", " ", text, flags=re.IGNORECASE), "in two days"
    if "tomorrow" in lowered or re.search(r"\btmr\b", lowered):
        when = today + timedelta(days=1)
        return when, re.sub(r"\btomorrow\b|\btmr\b", " ", text, flags=re.IGNORECASE), "tomorrow"
    if "today" in lowered or "tonight" in lowered:
        return today, re.sub(r"\b(today|tonight)\b", " ", text, flags=re.IGNORECASE), "today"
    if "next week" in lowered:
        when = today + timedelta(days=7)
        return when, re.sub(r"next week", " ", text, flags=re.IGNORECASE), when.isoformat()

    for word, index in WEEKDAYS.items():
        if re.search(rf"\b{word}\b", lowered):
            delta = (index - today.weekday()) % 7
            delta = delta or 7  # "fri" on a Friday means the next one
            when = today + timedelta(days=delta)
            return when, re.sub(rf"\b{word}\b", " ", text, flags=re.IGNORECASE), when.strftime("%a %d %b")

    return today, text, "today"


def _priority(text: str) -> Tuple[str, str]:
    marks = text.count("!")
    body = text.replace("!", " ")
    if marks >= 2 or re.search(r"\burgent\b|\basap\b", body, re.IGNORECASE):
        return "Urgent", re.sub(r"\b(urgent|asap)\b", " ", body, flags=re.IGNORECASE)
    if marks == 1 or re.search(r"\bhigh\s*(priority)?\b", body, re.IGNORECASE):
        return "High", re.sub(r"\bhigh\s*(priority)?\b", " ", body, flags=re.IGNORECASE)
    if re.search(r"\blow\s*priority\b", body, re.IGNORECASE):
        return "Low", re.sub(r"\blow\s*priority\b", " ", body, flags=re.IGNORECASE)
    return "Medium", body


def _clean(text: str) -> str:
    text = re.sub(r"\s+", " ", text or "").strip(" ,.-")
    return text[:1].upper() + text[1:] if text else ""


def _strip_money_words(text: str) -> str:
    text = re.sub(r"\b(rs\.?|pkr|rupees?|dollars?|usd)\b", " ", text, flags=re.IGNORECASE)
    text = re.sub(r"\b(spent|spend|paid|pay|bought|expense|expenses|income|earned|received)\b", " ", text, flags=re.IGNORECASE)
    text = re.sub(r"\b(on|for|at|to)\b", " ", text, flags=re.IGNORECASE)
    return _clean(text)


# --------------------------------------------------------------------------- #
# Public API
# --------------------------------------------------------------------------- #

def parse(text: str, today: Optional[date] = None) -> Dict[str, Any]:
    """
    Turns one sentence into a record description.

    Raises ``CaptureError`` when nothing recognisable is found, so the UI can
    show a short hint instead of silently ignoring the line.
    """
    today = today or date.today()
    raw = (text or "").strip()
    if not raw:
        raise CaptureError("Type something to capture.")

    lowered = raw.lower()

    # -- task -------------------------------------------------------------- #
    # Checked before the other kinds so "task water the plants" stays a task.
    if re.match(r"^(task|todo|to-do)\b", lowered) or re.search(r"\bremind me\b", lowered):
        body = re.sub(r"^(task|todo|to-do)\b[:\s]*", "", raw, flags=re.IGNORECASE)
        body = re.sub(r"\bremind me (to )?\b", "", body, flags=re.IGNORECASE)
        body = re.sub(r"\b(task|todo)\b[:\s]*", "", body, flags=re.IGNORECASE)
        when, body, label = _parse_when(body, today)
        priority, body = _priority(body)
        title = _clean(body)
        if not title:
            raise CaptureError("A task needs a title, e.g. task pay rent fri.")
        return {
            "kind": "task",
            "text": raw,
            "fields": {"title": title, "priority": priority, "due_date": when.isoformat()},
            "summary": f"Task · {title} · {label} · {priority}",
            "view": "Tasks",
        }

    # -- water ------------------------------------------------------------- #
    if re.search(r"\b(water|hydrat\w*|drank|drink)\b", lowered):
        amount = None
        ml = _ML.search(raw)
        if ml:
            amount = int(ml.group(1))
        elif re.search(r"glass|cup", lowered):
            amount = None  # the account's glass size fills this in on commit
        elif re.search(r"\d", raw):
            amount = int(_amount(raw) or 0) or None
        if amount is not None and not 50 <= amount <= 2000:
            raise CaptureError("Water amounts must be between 50 and 2000 ml.")
        return {
            "kind": "water",
            "text": raw,
            "fields": {"amount_ml": amount},
            "summary": f"Water · {amount} ml" if amount else "Water · one glass",
            "view": "Today",
        }

    # -- focus ------------------------------------------------------------- #
    if re.search(r"\b(focus(?:ed)?|studied|study|pomodoro)\b", lowered):
        minutes = _amount(raw)
        if not minutes:
            raise CaptureError("How many minutes? e.g. “focus 45 math”.")
        if not 1 <= int(minutes) <= 600:
            raise CaptureError("Focus sessions must be between 1 and 600 minutes.")
        rest = re.sub(r"\b(focus(?:ed)?|studied|study|pomodoro|minutes?|mins?|min)\b", " ", raw, flags=re.IGNORECASE)
        rest = _clean(re.sub(r"\d+", " ", rest))
        subject = rest or "General Deep Work"
        return {
            "kind": "focus",
            "text": raw,
            "fields": {"minutes": int(minutes), "subject": subject},
            "summary": f"Focus · {int(minutes)} min · {subject}",
            "view": "Study",
        }

    # -- money ------------------------------------------------------------- #
    money_words = re.search(r"\b(spent|spend|paid|pay|bought|income|earned|received)\b", lowered)
    category_hint = re.match(r"^(expense|income)\b", lowered)
    if money_words or category_hint:
        kind = "income" if re.search(r"\b(income|earned|received|salary)\b", lowered) else "expense"
        amount = _amount(raw)
        if not amount:
            raise CaptureError("How much? e.g. “spent 1,400 on groceries”.")
        if amount <= 0:
            raise CaptureError("The amount must be greater than zero.")
        when, rest, _label = _parse_when(raw, today)
        description = _clean(re.sub(r"\b(expense|income)\b", " ", rest, flags=re.IGNORECASE))
        description = _strip_money_words(description)
        from services.expense_service import suggest_category_from_description

        category = suggest_category_from_description(description, default_category="Other")
        if kind == "income" and category in ("Other", "Salary"):
            category = "Salary"
        return {
            "kind": kind,
            "text": raw,
            "fields": {
                "amount": float(amount),
                "category": category,
                "date": when.isoformat(),
                "description": description,
            },
            "summary": f"{KIND_LABELS[kind]} · {category} · {amount:,.0f} · {when.isoformat()}",
            "view": "Expenses" if kind == "expense" else "Expenses",
        }

    raise CaptureError(
        "Try “spent 1,400 on groceries”, “task pay rent fri”, “water 300” or “focus 45 math”."
    )


def commit(parsed: Dict[str, Any]) -> Dict[str, Any]:
    """Writes a parsed capture and returns a short confirmation."""
    kind = parsed["kind"]
    fields = parsed["fields"]

    if kind == "expense" or kind == "income":
        from services.expense_service import add_transaction, format_currency

        add_transaction(
            "Expense" if kind == "expense" else "Income",
            fields["category"],
            fields["amount"],
            fields["date"],
            fields.get("description", ""),
        )
        verb = "Logged expense" if kind == "expense" else "Logged income"
        return {
            "ok": True,
            "message": f"{verb} · {fields['category']} {format_currency(fields['amount'])}",
            "view": "Expenses",
        }

    if kind == "task":
        from services.task_service import create_task

        create_task(fields["title"], fields["priority"], fields["due_date"])
        return {
            "ok": True,
            "message": f"Task added · {fields['title']} · due {fields['due_date']}",
            "view": "Tasks",
        }

    if kind == "water":
        from services import hydration_service as hydration

        state = hydration.log_water(fields.get("amount_ml"))
        return {
            "ok": True,
            "message": f"Water logged · {hydration.format_ml(state['total_ml'])} today",
            "view": "Today",
        }

    if kind == "focus":
        from services.study_service import log_study_session

        log_study_session(fields["subject"], fields["minutes"])
        return {
            "ok": True,
            "message": f"Focus session logged · {fields['minutes']} min · {fields['subject']}",
            "view": "Study",
        }

    raise CaptureError(f"Unknown capture kind '{kind}'.")


def capture(text: str, today: Optional[date] = None) -> Dict[str, Any]:
    """Parse and immediately commit — the one-call shorthand."""
    return commit(parse(text, today))


def hint() -> str:
    """The examples line shown under the capture box."""
    return "spent 1,400 on groceries · task pay rent fri !urgent · water 300 · focus 45 math"
