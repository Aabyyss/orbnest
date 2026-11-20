"""
Expense & Financial Intelligence Service Module
Provides transaction recording, category inference, monthly budgeting,
spending breakdown, and financial summary calculations.
"""

from datetime import datetime, date
from typing import List, Dict, Any, Optional
from database.connection import db_session
from config.settings import EXPENSE_TYPES, EXPENSE_CATEGORIES

# Heuristic keyword-to-category dictionary for automated suggestion
KEYWORD_CATEGORY_RULES = {
    "Housing": ["rent", "mortgage", "hoa", "apartment", "landlord", "lease"],
    "Food & Dining": ["grocery", "groceries", "restaurant", "cafe", "coffee", "starbucks", "dinner", "lunch", "breakfast", "burger", "pizza", "supermarket", "whole foods", "trader joe"],
    "Transportation": ["uber", "lyft", "gas", "fuel", "metro", "subway", "train", "flight", "airline", "parking", "toll", "bus", "taxi"],
    "Utilities": ["electric", "water", "internet", "wifi", "broadband", "gas bill", "utility", "trash", "mobile", "phone bill"],
    "Healthcare": ["doctor", "pharmacy", "medicine", "dental", "hospital", "clinic", "health", "prescription", "gym", "fitness"],
    "Entertainment": ["netflix", "spotify", "cinema", "movie", "game", "steam", "concert", "hulu", "disney", "youtube"],
    "Shopping": ["amazon", "ebay", "clothing", "shoes", "mall", "walmart", "target", "electronics"],
    "Work & Education": ["book", "course", "udemy", "coursera", "software", "aws", "github", "domain", "hosting", "office"],
    "Salary": ["salary", "paycheck", "employer", "wages", "direct deposit"],
    "Investment": ["dividend", "stock", "etf", "crypto", "interest", "capital gain"],
    "Freelance": ["client", "upwork", "fiverr", "invoice", "consulting", "contract"],
}


def suggest_category_from_description(description: str, default_category: str = "Other") -> str:
    """
    Infers the most appropriate category based on keywords in the description.
    """
    desc_lower = description.lower()
    for category, keywords in KEYWORD_CATEGORY_RULES.items():
        for kw in keywords:
            if kw in desc_lower:
                return category
    return default_category


def _validate_date_string(date_str: str) -> str:
    """Validates that a date string matches YYYY-MM-DD format."""
    try:
        parsed = datetime.strptime(date_str.strip(), "%Y-%m-%d")
        return parsed.strftime("%Y-%m-%d")
    except (ValueError, AttributeError) as exc:
        raise ValueError(f"Invalid date '{date_str}'. Expected format YYYY-MM-DD.") from exc


def add_transaction(
    trans_type: str,
    category: str,
    amount: float,
    date_str: str,
    description: str = "",
) -> int:
    """
    Records a financial transaction (Expense or Income).
    
    Args:
        trans_type: 'Expense' or 'Income'.
        category: Must be in EXPENSE_CATEGORIES.
        amount: Transaction amount (must be positive).
        date_str: ISO date string (YYYY-MM-DD).
        description: Optional narrative or notes.
        
    Returns:
        The new transaction ID.
    """
    cleaned_type = trans_type.strip().capitalize()
    if cleaned_type not in EXPENSE_TYPES:
        raise ValueError(f"Invalid transaction type '{trans_type}'. Allowed: {EXPENSE_TYPES}")

    cleaned_cat = category.strip()
    if cleaned_cat not in EXPENSE_CATEGORIES:
        # If user passed custom, fall back to Other or append
        cleaned_cat = "Other"

    try:
        val_amount = float(amount)
        if val_amount <= 0:
            raise ValueError("Amount must be greater than zero.")
    except (TypeError, ValueError) as exc:
        raise ValueError("Invalid amount. Must be a positive numeric value.") from exc

    validated_date = _validate_date_string(date_str)
    created_at = datetime.now().isoformat()

    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO expenses (type, category, amount, date, description, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (cleaned_type, cleaned_cat, round(val_amount, 2), validated_date, description.strip(), created_at),
        )
        return int(cursor.lastrowid)


def get_transactions(
    trans_type: Optional[str] = None,
    category: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = 200,
) -> List[Dict[str, Any]]:
    """
    Queries transactions with filters and date bounds.
    """
    query = "SELECT * FROM expenses WHERE 1=1"
    params: List[Any] = []

    if trans_type and trans_type != "All":
        query += " AND type = ?"
        params.append(trans_type)

    if category and category != "All":
        query += " AND category = ?"
        params.append(category)

    if start_date:
        query += " AND date >= ?"
        params.append(_validate_date_string(start_date))

    if end_date:
        query += " AND date <= ?"
        params.append(_validate_date_string(end_date))

    if search and search.strip():
        query += " AND description LIKE ?"
        params.append(f"%{search.strip()}%")

    query += " ORDER BY date DESC, id DESC LIMIT ?"
    params.append(limit)

    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)
        rows = cursor.fetchall()
        return [dict(r) for r in rows]


def delete_transaction(transaction_id: int) -> bool:
    """Deletes a transaction by ID."""
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM expenses WHERE id = ?", (transaction_id,))
        return cursor.rowcount > 0


def get_financial_summary(month_str: Optional[str] = None) -> Dict[str, Any]:
    """
    Computes total income, total expenses, net balance, and savings rate.
    
    Args:
        month_str: Optional month filter formatted as 'YYYY-MM'.
                   If omitted, defaults to the current month.
    """
    if not month_str:
        month_str = date.today().strftime("%Y-%m")

    with db_session() as conn:
        cursor = conn.cursor()
        
        # Monthly aggregates
        cursor.execute(
            """
            SELECT type, SUM(amount) as total
            FROM expenses
            WHERE strftime('%Y-%m', date) = ?
            GROUP BY type
            """,
            (month_str,),
        )
        month_totals = {r["type"]: (r["total"] or 0.0) for r in cursor.fetchall()}

        # All-time aggregates
        cursor.execute("SELECT type, SUM(amount) as total FROM expenses GROUP BY type")
        all_time_totals = {r["type"]: (r["total"] or 0.0) for r in cursor.fetchall()}

    month_income = round(month_totals.get("Income", 0.0), 2)
    month_expense = round(month_totals.get("Expense", 0.0), 2)
    month_net = round(month_income - month_expense, 2)
    
    savings_rate = round((month_net / month_income) * 100, 1) if month_income > 0 else 0.0

    all_income = round(all_time_totals.get("Income", 0.0), 2)
    all_expense = round(all_time_totals.get("Expense", 0.0), 2)
    all_net = round(all_income - all_expense, 2)

    return {
        "month": month_str,
        "monthly_income": month_income,
        "monthly_expense": month_expense,
        "monthly_net": month_net,
        "savings_rate": savings_rate,
        "all_time_income": all_income,
        "all_time_expense": all_expense,
        "all_time_net": all_net,
    }


def get_spending_by_category(month_str: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Aggregates expense totals grouped by category for breakdown visualizations.
    """
    query = "SELECT category, SUM(amount) as total, COUNT(*) as count FROM expenses WHERE type = 'Expense'"
    params: List[Any] = []

    if month_str:
        query += " AND strftime('%Y-%m', date) = ?"
        params.append(month_str)

    query += " GROUP BY category ORDER BY total DESC"

    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)
        rows = cursor.fetchall()

    results = []
    grand_total = sum(r["total"] for r in rows) if rows else 0.0

    for r in rows:
        amount = round(r["total"], 2)
        pct = round((amount / grand_total) * 100, 1) if grand_total > 0 else 0.0
        results.append({
            "category": r["category"],
            "amount": amount,
            "count": r["count"],
            "percentage": pct,
        })
    return results


def get_monthly_trends(num_months: int = 6) -> List[Dict[str, Any]]:
    """
    Calculates month-over-month income, expense, and net balance trends.
    """
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT 
                strftime('%Y-%m', date) as month,
                type,
                SUM(amount) as total
            FROM expenses
            GROUP BY month, type
            ORDER BY month ASC
            """
        )
        rows = cursor.fetchall()

    # Organize by month
    grouped: Dict[str, Dict[str, float]] = {}
    for r in rows:
        m = r["month"]
        if m not in grouped:
            grouped[m] = {"Income": 0.0, "Expense": 0.0}
        grouped[m][r["type"]] = round(r["total"], 2)

    # Sort months and take the last num_months
    sorted_months = sorted(grouped.keys())[-num_months:]

    trends = []
    for m in sorted_months:
        inc = grouped[m]["Income"]
        exp = grouped[m]["Expense"]
        trends.append({
            "month": m,
            "income": inc,
            "expense": exp,
            "net": round(inc - exp, 2),
        })
    return trends


# --------------------------------------------------------------------------- #
# Budgeting & Currency Support
# --------------------------------------------------------------------------- #

def set_category_budget(category: str, monthly_limit: float) -> None:
    """Sets or updates the monthly budget limit for a category."""
    clean_cat = category.strip()
    limit = max(0.0, float(monthly_limit))
    now_iso = datetime.now().isoformat()
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO budgets (category, monthly_limit, created_at)
            VALUES (?, ?, ?)
            ON CONFLICT(category) DO UPDATE SET
                monthly_limit = excluded.monthly_limit
            """,
            (clean_cat, limit, now_iso),
        )


def get_category_budgets() -> Dict[str, float]:
    """Returns mapping of category -> monthly_limit."""
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT category, monthly_limit FROM budgets")
        rows = cursor.fetchall()
    return {r["category"]: float(r["monthly_limit"]) for r in rows}


def get_budget_status(month: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Computes spent vs budget limit for every budgeted category in the given month.
    """
    target_month = month or date.today().strftime("%Y-%m")
    budgets = get_category_budgets()
    spending = get_spending_by_category(month_str=target_month)
    spending_map = {s["category"]: s["amount"] for s in spending}

    status_list = []
    # Include all categories that have a budget or have spending
    all_cats = list(dict.fromkeys(list(budgets.keys()) + list(spending_map.keys())))
    for cat in all_cats:
        budget_limit = budgets.get(cat, 0.0)
        spent = spending_map.get(cat, 0.0)
        pct = round((spent / budget_limit) * 100, 1) if budget_limit > 0 else 0.0
        remaining = round(budget_limit - spent, 2)
        status_list.append({
            "category": cat,
            "budget": budget_limit,
            "spent": spent,
            "remaining": remaining,
            "percentage": pct,
            "is_exceeded": spent > budget_limit if budget_limit > 0 else False,
            "is_warning": (pct >= 85 and spent <= budget_limit) if budget_limit > 0 else False,
        })
    status_list.sort(key=lambda x: (x["is_exceeded"], x["percentage"]), reverse=True)
    return status_list


def format_currency(amount: float, currency: str | None = None) -> str:
    """
    Formats a number in the account's currency.

    ``currency`` may be passed explicitly; otherwise the preference saved by the
    account is used (PKR by default), so the dashboard, briefing, notifications
    and expense page all agree.
    """
    if currency is None:
        from services.preferences import get_currency

        currency = get_currency()
    curr = currency.upper().strip()
    if curr == "PKR":
        return f"Rs. {amount:,.0f}" if float(amount).is_integer() else f"Rs. {amount:,.2f}"
    return f"${amount:,.2f}"


def get_currency_preference() -> str:
    """The saved display currency for this account."""
    from services.preferences import get_currency

    return get_currency()


def set_currency_preference(code: str) -> str:
    """Saves the display currency so every module formats money the same way."""
    from services.preferences import set_currency

    return set_currency(code)


# --------------------------------------------------------------------------- #
# Receipt Parsing & CSV Export
# --------------------------------------------------------------------------- #

def parse_receipt_text(text: str) -> Dict[str, Any]:
    """
    Extracts transaction amount, vendor, date, and suggested category from raw text.
    Handles standard POS receipts, supermarket tickets, and bill text.
    """
    import re
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    if not lines:
        return {"amount": 0.0, "vendor": "Unknown Vendor", "date": date.today().isoformat(), "category": "Other"}

    # Vendor heuristic: first non-numeric header line
    vendor = "Receipt"
    for l in lines[:4]:
        if not re.search(r"\d{4}", l) and len(l) > 2 and not any(kw in l.lower() for kw in ["invoice", "receipt", "welcome", "tax"]):
            vendor = l[:35]
            break

    # Amount heuristic: find dollar, Rs, PKR or highest decimal amount near bottom
    amount = 0.0
    amount_patterns = [
        r"(?:total|amount|balance|due|net|subtotal|rs\.?|pkr|\$)\s*[:=]?\s*([0-9]+(?:\.[0-9]{1,2})?)",
        r"([0-9]+\.[0-9]{2})\s*$",
        r"([0-9]{2,6}(?:\.[0-9]{1,2})?)",
    ]
    for pat in amount_patterns:
        matches = re.findall(pat, text, re.IGNORECASE)
        if matches:
            try:
                # Find the maximum realistic amount or last total
                candidates = [float(m) for m in matches if 0 < float(m) < 1000000]
                if candidates:
                    amount = candidates[-1]  # 'total' is typically at the bottom
                    break
            except Exception:
                pass

    # Date heuristic
    date_val = date.today().isoformat()
    date_match = re.search(r"(\d{4}[-/]\d{2}[-/]\d{2})|(\d{2}[-/]\d{2}[-/]\d{4})", text)
    if date_match:
        raw_d = date_match.group(0).replace("/", "-")
        try:
            if re.match(r"^\d{4}-\d{2}-\d{2}$", raw_d):
                date_val = raw_d
            elif re.match(r"^\d{2}-\d{2}-\d{4}$", raw_d):
                parts = raw_d.split("-")
                date_val = f"{parts[2]}-{parts[0]}-{parts[1]}"
        except Exception:
            pass

    # Suggest category
    cat = suggest_category_from_description(f"{vendor} {text}")

    return {
        "amount": round(amount, 2),
        "vendor": vendor,
        "date": date_val,
        "category": cat,
    }


def export_expenses_csv() -> str:
    """Exports all transactions as a CSV string formatted for download."""
    import io
    import csv

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "Type", "Category", "Amount", "Date", "Description", "Created At"])

    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, type, category, amount, date, description, created_at FROM expenses ORDER BY date DESC, id DESC")
        for row in cursor.fetchall():
            writer.writerow([
                row["id"],
                row["type"],
                row["category"],
                row["amount"],
                row["date"],
                row["description"],
                row["created_at"],
            ])

    return output.getvalue()

