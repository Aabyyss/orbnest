"""
Services Package Initializer
Exposes business logic interfaces for all Command Center domains.
"""

from .task_service import (
    create_task,
    get_all_tasks,
    get_task_by_id,
    update_task,
    mark_task_status,
    delete_task,
    get_overdue_tasks,
    get_upcoming_tasks,
    get_task_metrics,
)

from .expense_service import (
    add_transaction,
    get_transactions,
    delete_transaction,
    get_financial_summary,
    get_spending_by_category,
    get_monthly_trends,
    suggest_category_from_description,
)

from .habit_service import (
    create_habit,
    get_habits,
    get_habit_by_id,
    update_habit,
    delete_habit,
    log_habit_progress,
    toggle_habit_log,
    get_habit_streak,
    get_weekly_matrix,
    get_habit_metrics,
)

from .document_service import (
    extract_text_from_file,
    ingest_document,
    get_all_documents,
    get_document_by_id,
    delete_document,
    search_document_chunks,
)

from .notification_service import (
    get_active_notifications,
    generate_daily_briefing,
)

from .analytics_service import (
    build_income_vs_expense_chart,
    build_category_donut_chart,
    build_productivity_gauge,
    build_priority_distribution_chart,
)

from .ai_service import (
    send_chat_message,
    get_chat_history,
    clear_chat_history,
)

from .voice_service import (
    SUPPORTED_VOICE_LANGUAGES,
    detect_language,
    transcribe_audio,
    generate_voice_agent_reply,
    synthesize_speech,
)

__all__ = [
    # Tasks
    "create_task", "get_all_tasks", "get_task_by_id", "update_task",
    "mark_task_status", "delete_task", "get_overdue_tasks", "get_upcoming_tasks", "get_task_metrics",
    # Expenses
    "add_transaction", "get_transactions", "delete_transaction",
    "get_financial_summary", "get_spending_by_category", "get_monthly_trends", "suggest_category_from_description",
    # Habits
    "create_habit", "get_habits", "get_habit_by_id", "update_habit",
    "delete_habit", "log_habit_progress", "toggle_habit_log", "get_habit_streak", "get_weekly_matrix", "get_habit_metrics",
    # Documents
    "extract_text_from_file", "ingest_document", "get_all_documents", "get_document_by_id", "delete_document", "search_document_chunks",
    # Notifications
    "get_active_notifications", "generate_daily_briefing",
    # Analytics
    "build_income_vs_expense_chart", "build_category_donut_chart", "build_productivity_gauge", "build_priority_distribution_chart",
    # AI Assistant
    "send_chat_message", "get_chat_history", "clear_chat_history",
    # Voice Agent
    "SUPPORTED_VOICE_LANGUAGES", "detect_language", "transcribe_audio",
    "generate_voice_agent_reply", "synthesize_speech",
]
