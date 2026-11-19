"""
iPad-Style Notes Service
Provides note creation, rich markdown content editing, folders, pinning,
search, and persistence across user sessions.
"""

from datetime import datetime
from typing import Any, Optional
from database.connection import db_session

DEFAULT_FOLDERS = ["Notes", "Work", "Personal", "Study & Ideas", "Archive"]


def create_note(
    title: str = "Untitled Note",
    content: str = "",
    folder: str = "Notes",
    is_pinned: bool = False,
    color: str = "#fef08a",
) -> int:
    """Creates a new note and returns its ID."""
    clean_title = (title or "").strip() or "Untitled Note"
    clean_folder = (folder or "").strip() or "Notes"
    now_iso = datetime.now().isoformat()

    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO notes (title, content, folder, is_pinned, color, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                clean_title,
                content or "",
                clean_folder,
                1 if is_pinned else 0,
                color or "#fef08a",
                now_iso,
                now_iso,
            ),
        )
        return cursor.lastrowid


def update_note(
    note_id: int,
    title: Optional[str] = None,
    content: Optional[str] = None,
    folder: Optional[str] = None,
    is_pinned: Optional[bool] = None,
    color: Optional[str] = None,
) -> bool:
    """Updates an existing note."""
    updates: list[str] = []
    params: list[Any] = []

    if title is not None:
        updates.append("title = ?")
        params.append(title.strip() or "Untitled Note")

    if content is not None:
        updates.append("content = ?")
        params.append(content)

    if folder is not None:
        updates.append("folder = ?")
        params.append(folder.strip() or "Notes")

    if is_pinned is not None:
        updates.append("is_pinned = ?")
        params.append(1 if is_pinned else 0)

    if color is not None:
        updates.append("color = ?")
        params.append(color)

    if not updates:
        return False

    updates.append("updated_at = ?")
    params.append(datetime.now().isoformat())
    params.append(note_id)

    query = f"UPDATE notes SET {', '.join(updates)} WHERE id = ?"

    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(query, tuple(params))
        return cursor.rowcount > 0


def get_all_notes(folder: Optional[str] = None, search: Optional[str] = None) -> list[dict[str, Any]]:
    """Retrieves notes ordered by pinned status first, then newest updated."""
    query = "SELECT * FROM notes"
    clauses: list[str] = []
    params: list[Any] = []

    if folder and folder.strip() and folder != "All Notes":
        clauses.append("folder = ?")
        params.append(folder.strip())

    if search and search.strip():
        clauses.append("(title LIKE ? OR content LIKE ?)")
        s_term = f"%{search.strip()}%"
        params.extend([s_term, s_term])

    if clauses:
        query += " WHERE " + " AND ".join(clauses)

    query += " ORDER BY is_pinned DESC, updated_at DESC"

    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(query, tuple(params))
        return [dict(r) for r in cursor.fetchall()]


def get_note_by_id(note_id: int) -> Optional[dict[str, Any]]:
    """Retrieves a single note by ID."""
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM notes WHERE id = ?", (note_id,))
        row = cursor.fetchone()
        return dict(row) if row else None


def delete_note(note_id: int) -> bool:
    """Deletes a note by ID."""
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM notes WHERE id = ?", (note_id,))
        return cursor.rowcount > 0


def toggle_pin_note(note_id: int) -> bool:
    """Toggles the pinned status of a note."""
    note = get_note_by_id(note_id)
    if not note:
        return False
    new_status = not bool(note["is_pinned"])
    return update_note(note_id, is_pinned=new_status)


def get_folders() -> list[str]:
    """Retrieves list of distinct folders plus default folders."""
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT DISTINCT folder FROM notes")
        rows = cursor.fetchall()
        db_folders = [r[0] for r in rows if r[0]]

    all_folders = list(dict.fromkeys(DEFAULT_FOLDERS + db_folders))
    return all_folders
