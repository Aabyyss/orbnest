"""
Read-through caching for the dashboard's aggregate queries.

Every cached function is keyed on ``db_signature()`` — the account's database
path plus the mtime/size of the database and its WAL file — so a write anywhere
in the app invalidates the cache on the next rerun, and two accounts signed in
at the same time never see each other's numbers.
"""

from __future__ import annotations

from typing import Any, Callable

import streamlit as st

from database.connection import db_signature
from services.expense_service import get_financial_summary
from services.habit_service import get_habit_metrics
from services.task_service import get_task_metrics


@st.cache_data(ttl=3600, show_spinner=False)
def _cached(key: str, signature: tuple, _fn: Callable[[], Any]) -> Any:
    # ``key`` and ``signature`` are the cache key. ``_fn`` is private (leading
    # underscore) so Streamlit skips hashing the callable itself — which means
    # every reader MUST pass a distinct ``key``, or they would share one entry.
    return _fn()


def _read(key: str, fn: Callable[[], Any]) -> Any:
    try:
        return _cached(key, db_signature(), fn)
    except Exception:
        # Caching must never be the reason a page fails to render.
        return fn()


def cached_task_metrics() -> dict:
    return _read("task_metrics", get_task_metrics)


def cached_financial_summary() -> dict:
    return _read("financial_summary", get_financial_summary)


def cached_habit_metrics() -> dict:
    return _read("habit_metrics", get_habit_metrics)
