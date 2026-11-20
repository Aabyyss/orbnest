"""
Import Service
Reads CSV files exported from a spreadsheet (or from Orbnest itself) into
transactions and tasks. Everything is validated first, so a bad file produces a
readable error list instead of a half-imported database.
"""

from __future__ import annotations

import csv
import io
from datetime import date, datetime
from typing import Any, Dict, List, Tuple

from config.settings import EXPENSE_CATEGORIES, TASK_PRIORITIES

_TXN_COLUMNS = {
    "date": ("date", "transaction date", "when", "day"),
    "type": ("type", "kind", "direction"),
    "category": ("category", "cat", "bucket"),
    "amount": ("amount", "value", "total", "sum"),
    "description": ("description", "merchant", "note", "notes", "details", "memo"),
}

_TASK_COLUMNS = {
    "title": ("title", "task", "name"),
    "priority": ("priority", "urgency"),
    "due_date": ("due date", "due", "deadline", "date"),
    "description": ("description", "note", "notes", "details"),
    "status": ("status", "state", "done"),
}

_DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%d-%m-%Y", "%Y/%m/%d")


def _read_rows(text: str) -> Tuple[List[Dict[str, str]], List[str]]:
    """Parses CSV text into normalised rows (lowercase, underscore-free headers)."""
    if not text or not text.strip():
        return [], ["The file is empty."]

    sample = text[:2048]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel

    reader = csv.DictReader(io.StringIO(text), dialect=dialect)
    if not reader.fieldnames:
        return [], ["No header row found. The first line must name the columns."]

    mapping = {
        (name or "").strip().lower().replace("_", " ").replace("-", " "): name
        for name in reader.fieldnames
    }
    rows: List[Dict[str, str]] = []
    for raw in reader:
        row = {}
        for key, original in mapping.items():
            row[key] = (raw.get(original) or "").strip()
        rows.append(row)
    return rows, []


def _column(rows: List[Dict[str, str]], aliases: Tuple[str, ...]) -> str | None:
    for alias in aliases:
        if rows and alias in rows[0]:
            return alias
    return None


def _parse_date(value: str) -> str | None:
    value = (value or "").strip()
    if not value:
        return None
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def _parse_amount(value: str) -> float | None:
    cleaned = (
        (value or "")
        .replace(",", "")
        .replace("rs.", "")
        .replace("rs", "")
        .replace("$", "")
        .replace("₨", "")
        .strip()
    )
    try:
        amount = float(cleaned)
    except ValueError:
        return None
    return amount if amount > 0 else None


def _normalise_type(value: str) -> str:
    lowered = (value or "").strip().lower()
    if lowered.startswith("inc") or lowered in {"credit", "in", "+"}:
        return "Income"
    return "Expense"


def _normalise_category(value: str, description: str) -> str:
    lowered = (value or "").strip().lower()
    for category in EXPENSE_CATEGORIES:
        if category.lower() == lowered:
            return category
    if not lowered:
        try:
            from services.expense_service import suggest_category_from_description

            suggested = suggest_category_from_description(description)
            if suggested in EXPENSE_CATEGORIES:
                return suggested
        except Exception:
            pass
    return "Other"


def parse_transactions_csv(text: str) -> Dict[str, Any]:
    """Validates a transactions CSV without touching the database."""
    rows, errors = _read_rows(text)
    if errors:
        return {"rows": [], "errors": errors}

    date_col = _column(rows, _TXN_COLUMNS["date"])
    amount_col = _column(rows, _TXN_COLUMNS["amount"])
    type_col = _column(rows, _TXN_COLUMNS["type"])
    category_col = _column(rows, _TXN_COLUMNS["category"])
    description_col = _column(rows, _TXN_COLUMNS["description"])

    if not date_col or not amount_col:
        return {
            "rows": [],
            "errors": [
                "Could not find a 'date' and an 'amount' column. "
                "Expected headers such as date,type,category,amount,description."
            ],
        }

    parsed: List[Dict[str, Any]] = []
    for index, row in enumerate(rows, start=2):
        iso_date = _parse_date(row.get(date_col, ""))
        if not iso_date:
            errors.append(f"Row {index}: date '{row.get(date_col, '')}' is not a recognised date.")
            continue
        amount = _parse_amount(row.get(amount_col, ""))
        if amount is None:
            errors.append(f"Row {index}: amount '{row.get(amount_col, '')}' is not a positive number.")
            continue
        description = row.get(description_col or "", "")
        parsed.append(
            {
                "date": iso_date,
                "type": _normalise_type(row.get(type_col or "", "")),
                "category": _normalise_category(row.get(category_col or "", ""), description),
                "amount": amount,
                "description": description[:200],
            }
        )

    return {"rows": parsed, "errors": errors}


def import_transactions_csv(text: str) -> Dict[str, Any]:
    """Validates then inserts. Returns counts, plus any row-level failures."""
    parsed = parse_transactions_csv(text)
    imported = 0
    failed = list(parsed["errors"])

    from services.expense_service import add_transaction

    for row in parsed["rows"]:
        try:
            add_transaction(
                trans_type=row["type"],
                category=row["category"],
                amount=row["amount"],
                date_str=row["date"],
                description=row["description"],
            )
            imported += 1
        except Exception as exc:
            failed.append(f"{row['date']} {row['description'][:30]}: {exc}")

    return {"imported": imported, "failed": failed, "rows": len(parsed["rows"])}


def parse_tasks_csv(text: str) -> Dict[str, Any]:
    rows, errors = _read_rows(text)
    if errors:
        return {"rows": [], "errors": errors}

    title_col = _column(rows, _TASK_COLUMNS["title"])
    if not title_col:
        return {
            "rows": [],
            "errors": ["Could not find a 'title' column. Expected headers such as title,priority,due_date."],
        }

    priority_col = _column(rows, _TASK_COLUMNS["priority"])
    due_col = _column(rows, _TASK_COLUMNS["due_date"])
    description_col = _column(rows, _TASK_COLUMNS["description"])

    priorities = {p.lower(): p for p in TASK_PRIORITIES}
    parsed: List[Dict[str, Any]] = []
    for index, row in enumerate(rows, start=2):
        title = row.get(title_col, "").strip()
        if not title:
            errors.append(f"Row {index}: title is empty.")
            continue
        due = _parse_date(row.get(due_col or "", "")) or date.today().isoformat()
        priority = priorities.get(row.get(priority_col or "", "").strip().lower(), "Medium")
        parsed.append(
            {
                "title": title[:200],
                "priority": priority,
                "due_date": due,
                "description": row.get(description_col or "", "")[:500],
            }
        )
    return {"rows": parsed, "errors": errors}


def import_tasks_csv(text: str) -> Dict[str, Any]:
    parsed = parse_tasks_csv(text)
    imported = 0
    failed = list(parsed["errors"])

    from services.task_service import create_task

    for row in parsed["rows"]:
        try:
            create_task(
                title=row["title"],
                priority=row["priority"],
                due_date=row["due_date"],
                description=row["description"],
            )
            imported += 1
        except Exception as exc:
            failed.append(f"{row['title'][:40]}: {exc}")

    return {"imported": imported, "failed": failed, "rows": len(parsed["rows"])}
