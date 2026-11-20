"""Views package initializer."""
from .dashboard_view import render_dashboard_view
from .tasks_view import render_tasks_view
from .expenses_view import render_expenses_view
from .habits_view import render_habits_view
from .documents_view import render_documents_view
from .assistant_view import render_assistant_view
from .voice_view import render_voice_view
from .study_view import render_study_view
from .notes_view import render_notes_view
from .today_view import render_today_view

__all__ = [
    "render_dashboard_view",
    "render_tasks_view",
    "render_expenses_view",
    "render_habits_view",
    "render_documents_view",
    "render_assistant_view",
    "render_voice_view",
    "render_study_view",
    "render_notes_view",
    "render_today_view",
]
