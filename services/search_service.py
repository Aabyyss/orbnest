"""
Cross-module search
One query across tasks, notes, finance, documents, habits and flashcards, so
the archive stays readable instead of becoming write-only.
"""

from __future__ import annotations

from typing import Any, Dict, List

from database.connection import db_session

MAX_TOTAL = 12


def _like(term: str) -> str:
    return f"%{term.strip()}%"


def _task_hits(term: str, limit: int) -> List[Dict[str, Any]]:
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT id, title, description, status, due_date FROM tasks
            WHERE archived_at IS NULL AND (title LIKE ? OR description LIKE ?)
            ORDER BY due_date ASC LIMIT ?
            """,
            (_like(term), _like(term), limit),
        ).fetchall()
    return [
        {
            "module": "Tasks",
            "view": "📋 Task Management",
            "title": row["title"],
            "snippet": (row["description"] or "")[:120],
            "meta": f"{row['status']} · due {row['due_date']}",
        }
        for row in rows
    ]


def _note_hits(term: str, limit: int) -> List[Dict[str, Any]]:
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT id, title, content, folder FROM notes
            WHERE title LIKE ? OR content LIKE ?
            ORDER BY updated_at DESC LIMIT ?
            """,
            (_like(term), _like(term), limit),
        ).fetchall()
    results = []
    for row in rows:
        content = row["content"] or ""
        lowered = content.lower()
        index = lowered.find(term.strip().lower())
        start = max(0, index - 40) if index >= 0 else 0
        results.append(
            {
                "module": "Notes",
                "view": "📝 iPad Notes",
                "title": row["title"],
                "snippet": content[start : start + 140].replace("\n", " "),
                "meta": row["folder"],
            }
        )
    return results


def _finance_hits(term: str, limit: int) -> List[Dict[str, Any]]:
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT id, date, type, category, amount, description FROM expenses
            WHERE description LIKE ? OR category LIKE ?
            ORDER BY date DESC LIMIT ?
            """,
            (_like(term), _like(term), limit),
        ).fetchall()
    return [
        {
            "module": "Finance",
            "view": "💰 Financial Intelligence",
            "title": row["description"] or row["category"],
            "snippet": f"{row['type']} · {row['category']}",
            "meta": f"{row['date']} · {row['amount']:,.0f}",
        }
        for row in rows
    ]


def _document_hits(term: str, limit: int) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    with db_session() as conn:
        rows = conn.execute(
            "SELECT id, filename FROM documents WHERE filename LIKE ? LIMIT ?",
            (_like(term), limit),
        ).fetchall()
    for row in rows:
        results.append(
            {
                "module": "Documents",
                "view": "📄 Document Intelligence",
                "title": row["filename"],
                "snippet": "Document name matches your search.",
                "meta": "document",
            }
        )

    try:
        from services.document_service import search_document_chunks

        for chunk in search_document_chunks(term, top_k=max(1, limit - len(results))):
            results.append(
                {
                    "module": "Documents",
                    "view": "📄 Document Intelligence",
                    "title": chunk["filename"],
                    "snippet": chunk["chunk_text"][:160].replace("\n", " "),
                    "meta": f"chunk {chunk['chunk_index'] + 1}",
                }
            )
    except Exception:
        pass
    return results


def _habit_hits(term: str, limit: int) -> List[Dict[str, Any]]:
    with db_session() as conn:
        rows = conn.execute(
            "SELECT id, name, description FROM habits WHERE name LIKE ? OR description LIKE ? LIMIT ?",
            (_like(term), _like(term), limit),
        ).fetchall()
    return [
        {
            "module": "Habits",
            "view": "🎯 Habit & Streaks",
            "title": row["name"],
            "snippet": (row["description"] or "")[:120],
            "meta": "habit",
        }
        for row in rows
    ]


def _flashcard_hits(term: str, limit: int) -> List[Dict[str, Any]]:
    with db_session() as conn:
        rows = conn.execute(
            "SELECT front, back FROM document_flashcards WHERE front LIKE ? OR back LIKE ? LIMIT ?",
            (_like(term), _like(term), limit),
        ).fetchall()
    return [
        {
            "module": "Flashcards",
            "view": "📅 Today",
            "title": row["front"],
            "snippet": (row["back"] or "")[:140],
            "meta": "card",
        }
        for row in rows
    ]


def search_everything(query: str, per_module: int = 3) -> List[Dict[str, Any]]:
    """Searches each module in turn; a broken module never blocks the others."""
    term = (query or "").strip()
    if len(term) < 2:
        return []

    searchers = (
        _task_hits,
        _note_hits,
        _finance_hits,
        _document_hits,
        _habit_hits,
        _flashcard_hits,
    )
    results: List[Dict[str, Any]] = []
    for searcher in searchers:
        try:
            results.extend(searcher(term, per_module))
        except Exception:
            continue
    return results[:MAX_TOTAL]
