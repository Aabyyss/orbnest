"""
Per-account preferences.

Stored in the account's own database (``app_settings``) so two people on the
same machine can keep different currencies without a new column on every table.
"""

from __future__ import annotations

from datetime import datetime

from database.connection import db_session

CURRENCY_KEY = "currency"
DEFAULT_CURRENCY = "PKR"
SUPPORTED_CURRENCIES = ("PKR", "USD")


def get_setting(key: str, default: str | None = None) -> str | None:
    try:
        with db_session() as conn:
            row = conn.execute(
                "SELECT value FROM app_settings WHERE key = ?", (key,)
            ).fetchone()
    except Exception:
        # A database that predates the preferences table simply uses defaults.
        return default
    return row[0] if row is not None else default


def set_setting(key: str, value: str) -> None:
    with db_session() as conn:
        conn.execute(
            "INSERT INTO app_settings (key, value, updated_at) VALUES (?, ?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value, "
            "updated_at = excluded.updated_at",
            (key, str(value), datetime.now().isoformat()),
        )


def get_currency() -> str:
    """The account's display currency, always one of SUPPORTED_CURRENCIES."""
    value = (get_setting(CURRENCY_KEY, DEFAULT_CURRENCY) or DEFAULT_CURRENCY).upper().strip()
    return value if value in SUPPORTED_CURRENCIES else DEFAULT_CURRENCY


def set_currency(code: str) -> str:
    cleaned = (code or "").upper().strip()
    if cleaned not in SUPPORTED_CURRENCIES:
        raise ValueError(f"Unsupported currency '{code}'. Choose one of {SUPPORTED_CURRENCIES}.")
    set_setting(CURRENCY_KEY, cleaned)
    return cleaned
