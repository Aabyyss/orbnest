"""
Task Service Module
Provides business logic, validation, CRUD operations, metrics,
and overdue/deadline analysis for the Task Management module.
"""

from datetime import datetime, date, timedelta
from typing import List, Dict, Any, Optional
from database.connection import db_session
from config.settings import TASK_PRIORITIES, TASK_STATUSES


def _validate_date_string(date_str: str) -> str:
    """Validates that a date string matches YYYY-MM-DD format."""
    try:
        parsed = datetime.strptime(date_str.strip(), "%Y-%m-%d")
        return parsed.strftime("%Y-%m-%d")
    except (ValueError, AttributeError) as exc:
        raise ValueError(f"Invalid date '{date_str}'. Expected format YYYY-MM-DD.") from exc


def create_task(
    title: str,
    priority: str,
    due_date: str,
    description: str = "",
) -> int:
    """
    Creates a new task in the database.
    
    Args:
        title: The task summary (must be non-empty).
        priority: One of 'Low', 'Medium', 'High', 'Urgent'.
        due_date: Due date string formatted as YYYY-MM-DD.
        description: Optional detailed notes.
        
    Returns:
        The newly created task ID.
        
    Raises:
        ValueError: If validation fails.
    """
    cleaned_title = title.strip()
    if not cleaned_title:
        raise ValueError("Task title cannot be empty.")
    
    cleaned_priority = priority.strip().capitalize()
    if cleaned_priority not in TASK_PRIORITIES:
        raise ValueError(f"Invalid priority '{priority}'. Allowed: {TASK_PRIORITIES}")
    
    validated_date = _validate_date_string(due_date)
    created_at = datetime.now().isoformat()
    
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO tasks (title, description, priority, status, due_date, created_at, completed_at)
            VALUES (?, ?, ?, 'Pending', ?, ?, NULL)
            """,
            (cleaned_title, description.strip(), cleaned_priority, validated_date, created_at),
        )
        return int(cursor.lastrowid)


def get_all_tasks(
    status: Optional[str] = None,
    priority: Optional[str] = None,
    search: Optional[str] = None,
    sort_by: str = "due_date ASC",
    include_archived: bool = False,
) -> List[Dict[str, Any]]:
    """
    Retrieves tasks filtered by status, priority, and optional search query.
    
    Args:
        status: Filter by status ('Pending', 'In Progress', 'Completed') or None for all.
        priority: Filter by priority ('Low', 'Medium', 'High', 'Urgent') or None for all.
        search: Substring search in title or description.
        sort_by: SQL sort clause (defaults to due_date ASC).
        
    Returns:
        List of task dictionaries with calculated overdue flags.
    """
    today_str = date.today().isoformat()
    query = "SELECT * FROM tasks WHERE 1=1"
    params: List[Any] = []

    if include_archived:
        query += " AND archived_at IS NOT NULL"
    else:
        query += " AND archived_at IS NULL"

    if status and status != "All":
        query += " AND status = ?"
        params.append(status)

    if priority and priority != "All":
        query += " AND priority = ?"
        params.append(priority)

    if search and search.strip():
        query += " AND (title LIKE ? OR description LIKE ?)"
        like_term = f"%{search.strip()}%"
        params.extend([like_term, like_term])

    allowed_sorts = {
        "due_date ASC": "due_date ASC, priority DESC",
        "due_date DESC": "due_date DESC",
        "priority DESC": "CASE priority WHEN 'Urgent' THEN 1 WHEN 'High' THEN 2 WHEN 'Medium' THEN 3 ELSE 4 END ASC",
        "created_at DESC": "created_at DESC",
    }
    order_clause = allowed_sorts.get(sort_by, "due_date ASC")
    query += f" ORDER BY {order_clause}"

    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)
        rows = cursor.fetchall()

    tasks = []
    for row in rows:
        item = dict(row)
        # Dynamic calculation: is this task overdue?
        item["is_overdue"] = bool(item["status"] != "Completed" and item["due_date"] < today_str)
        tasks.append(item)
    return tasks


def get_task_by_id(task_id: int) -> Optional[Dict[str, Any]]:
    """Retrieves a single task by its primary key ID."""
    today_str = date.today().isoformat()
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
        row = cursor.fetchone()
        if not row:
            return None
        item = dict(row)
        item["is_overdue"] = bool(item["status"] != "Completed" and item["due_date"] < today_str)
        return item


def update_task(
    task_id: int,
    title: str,
    priority: str,
    due_date: str,
    description: str = "",
) -> bool:
    """Updates an existing task's core details."""
    cleaned_title = title.strip()
    if not cleaned_title:
        raise ValueError("Task title cannot be empty.")
    
    cleaned_priority = priority.strip().capitalize()
    if cleaned_priority not in TASK_PRIORITIES:
        raise ValueError(f"Invalid priority '{priority}'. Allowed: {TASK_PRIORITIES}")
    
    validated_date = _validate_date_string(due_date)

    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE tasks
            SET title = ?, priority = ?, due_date = ?, description = ?
            WHERE id = ?
            """,
            (cleaned_title, cleaned_priority, validated_date, description.strip(), task_id),
        )
        return cursor.rowcount > 0


def mark_task_status(task_id: int, status: str) -> bool:
    """
    Changes a task's status. If set to 'Completed', stamps completed_at timestamp.
    """
    cleaned_status = status.strip()
    if cleaned_status not in TASK_STATUSES:
        raise ValueError(f"Invalid status '{status}'. Allowed: {TASK_STATUSES}")
    
    completed_at = datetime.now().isoformat() if cleaned_status == "Completed" else None

    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE tasks
            SET status = ?, completed_at = ?
            WHERE id = ?
            """,
            (cleaned_status, completed_at, task_id),
        )
        return cursor.rowcount > 0


def delete_task(task_id: int) -> bool:
    """Deletes a task by ID."""
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        return cursor.rowcount > 0


def archive_task(task_id: int) -> bool:
    """Retires a task without deleting it (hidden from boards and metrics)."""
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE tasks SET archived_at = ? WHERE id = ? AND archived_at IS NULL",
            (datetime.now().isoformat(), task_id),
        )
        return cursor.rowcount > 0


def restore_task(task_id: int) -> bool:
    """Brings an archived task back onto the board."""
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE tasks SET archived_at = NULL WHERE id = ?", (task_id,))
        return cursor.rowcount > 0


def archive_completed_tasks(before: Optional[str] = None) -> int:
    """
    Archives completed tasks, optionally only those finished before an ISO date.
    Returns how many tasks were retired.
    """
    sql = "UPDATE tasks SET archived_at = ? WHERE status = 'Completed' AND archived_at IS NULL"
    params: List[Any] = [datetime.now().isoformat()]
    if before:
        sql += " AND COALESCE(completed_at, due_date) < ?"
        params.append(before)
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(sql, tuple(params))
        return int(cursor.rowcount or 0)


def count_archived_tasks() -> int:
    with db_session() as conn:
        row = conn.execute(
            "SELECT COUNT(*) AS cnt FROM tasks WHERE archived_at IS NOT NULL"
        ).fetchone()
    return int(row["cnt"] or 0)


def get_overdue_tasks() -> List[Dict[str, Any]]:
    """Returns all uncompleted tasks whose due_date is before today."""
    today_str = date.today().isoformat()
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT * FROM tasks
            WHERE status != 'Completed' AND due_date < ? AND archived_at IS NULL
            ORDER BY due_date ASC
            """,
            (today_str,),
        )
        rows = cursor.fetchall()
        tasks = [dict(r) for r in rows]
        for t in tasks:
            t["is_overdue"] = True
        return tasks


def get_upcoming_tasks(days_ahead: int = 7) -> List[Dict[str, Any]]:
    """Returns uncompleted tasks due between today and days_ahead."""
    today = date.today()
    start_str = today.isoformat()
    end_str = (today + timedelta(days=days_ahead)).isoformat()
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT * FROM tasks
            WHERE status != 'Completed' AND due_date >= ? AND due_date <= ? AND archived_at IS NULL
            ORDER BY due_date ASC
            """,
            (start_str, end_str),
        )
        rows = cursor.fetchall()
        tasks = [dict(r) for r in rows]
        for t in tasks:
            t["is_overdue"] = False
        return tasks


def get_task_focus_minutes() -> Dict[int, int]:
    """
    Focus minutes logged against each task, from the study ledger.

    Returns ``{task_id: minutes}``; empty when the schema has no task link yet.
    """
    try:
        with db_session() as conn:
            rows = conn.execute(
                "SELECT task_id, SUM(duration_minutes) AS mins FROM study_sessions "
                "WHERE task_id IS NOT NULL AND session_type NOT IN ('Short Break', 'Long Break') "
                "GROUP BY task_id"
            ).fetchall()
    except Exception:
        return {}
    return {int(r["task_id"]): int(r["mins"] or 0) for r in rows}


def get_open_tasks_for_focus() -> List[Dict[str, Any]]:
    """Open tasks, newest deadline first — used to pick what a session was for."""
    return get_all_tasks(status="Pending", sort_by="due_date ASC")


def get_task_metrics() -> Dict[str, Any]:
    """
    Aggregates comprehensive task metrics for statistics and analytics cards.
    """
    today_str = date.today().isoformat()
    start_of_week = (date.today() - timedelta(days=date.today().weekday())).isoformat()

    with db_session() as conn:
        cursor = conn.cursor()

        # Total counts by status
        cursor.execute("SELECT status, COUNT(*) as cnt FROM tasks WHERE archived_at IS NULL GROUP BY status")
        status_counts = {r["status"]: r["cnt"] for r in cursor.fetchall()}
        
        total = sum(status_counts.values())
        completed = status_counts.get("Completed", 0)
        pending = status_counts.get("Pending", 0)
        in_progress = status_counts.get("In Progress", 0)
        active_count = pending + in_progress

        # Overdue count
        cursor.execute(
            "SELECT COUNT(*) as cnt FROM tasks WHERE archived_at IS NULL AND status != 'Completed' AND due_date < ?",
            (today_str,),
        )
        overdue_count = cursor.fetchone()["cnt"]

        # Due today
        cursor.execute(
            "SELECT COUNT(*) as cnt FROM tasks WHERE archived_at IS NULL AND status != 'Completed' AND due_date = ?",
            (today_str,),
        )
        due_today_count = cursor.fetchone()["cnt"]

        # Completed this week
        cursor.execute(
            "SELECT COUNT(*) as cnt FROM tasks WHERE archived_at IS NULL AND status = 'Completed' AND completed_at >= ?",
            (start_of_week,),
        )
        completed_this_week = cursor.fetchone()["cnt"]

        # Counts by priority
        cursor.execute("SELECT priority, COUNT(*) as cnt FROM tasks WHERE archived_at IS NULL GROUP BY priority")
        priority_counts = {r["priority"]: r["cnt"] for r in cursor.fetchall()}

    completion_rate = round((completed / total) * 100, 1) if total > 0 else 0.0

    return {
        "total": total,
        "completed": completed,
        "pending": pending,
        "in_progress": in_progress,
        "active": active_count,
        "overdue": overdue_count,
        "due_today": due_today_count,
        "completed_this_week": completed_this_week,
        "completion_rate": completion_rate,
        "priority_distribution": priority_counts,
    }
