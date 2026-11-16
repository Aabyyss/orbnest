"""
Comprehensive Test Suite for All Services
Tests TaskService, ExpenseService, HabitService, DocumentService,
NotificationService, AnalyticsService, and AIService.
"""

import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from database.schema import init_db
from database.connection import db_session
from services.task_service import create_task, mark_task_status, get_task_metrics, get_overdue_tasks
from services.expense_service import add_transaction, get_financial_summary
from services.habit_service import create_habit, toggle_habit_log, get_habit_metrics
from services.document_service import ingest_document, get_all_documents, search_document_chunks, delete_document
from services.notification_service import get_active_notifications, generate_daily_briefing
from services.analytics_service import (
    build_income_vs_expense_chart,
    build_category_donut_chart,
    build_productivity_gauge,
    build_priority_distribution_chart,
)
from services.ai_service import send_chat_message, get_chat_history, clear_chat_history


class TestAllServices(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()

    def setUp(self):
        with db_session() as conn:
            conn.execute("DELETE FROM chat_messages;")
            conn.execute("DELETE FROM document_chunks;")
            conn.execute("DELETE FROM documents;")
            conn.execute("DELETE FROM habit_logs;")
            conn.execute("DELETE FROM habits;")
            conn.execute("DELETE FROM expenses;")
            conn.execute("DELETE FROM tasks;")

    # 1. Document Service Tests
    def test_document_ingestion_and_search(self):
        sample_text = (
            "Antigravity Command Center Architecture Overview. "
            "The system uses Streamlit for frontend presentation and SQLite for persistent storage. "
            "All financial transactions and task statuses are recorded safely with ACID compliance."
        )
        file_bytes = sample_text.encode("utf-8")
        doc_id = ingest_document("architecture.txt", file_bytes)
        self.assertIsInstance(doc_id, int)

        docs = get_all_documents()
        self.assertEqual(len(docs), 1)
        self.assertEqual(docs[0]["filename"], "architecture.txt")

        # Search for keyword
        results = search_document_chunks("Streamlit SQLite")
        self.assertTrue(len(results) > 0)
        self.assertEqual(results[0]["document_id"], doc_id)

        # Delete document
        deleted = delete_document(doc_id)
        self.assertTrue(deleted)
        self.assertEqual(len(get_all_documents()), 0)

    # 2. Notification Service Tests
    def test_notifications_and_daily_briefing(self):
        yesterday = (date.today() - timedelta(days=1)).isoformat()
        create_task("Late Report", "Urgent", yesterday)
        create_habit("Read Books")

        notifications = get_active_notifications()
        self.assertTrue(any(n["level"] == "danger" for n in notifications))
        self.assertTrue(any(n["category"] == "Habits" for n in notifications))

        briefing = generate_daily_briefing()
        self.assertIn("Executive Briefing", briefing)
        self.assertIn("Productivity", briefing)

    # 3. Analytics Service Tests
    def test_analytics_figure_generation(self):
        gauge = build_productivity_gauge(75.5)
        self.assertIsNotNone(gauge)

        donut = build_category_donut_chart([{"category": "Food", "amount": 120.0}])
        self.assertIsNotNone(donut)

        bar = build_income_vs_expense_chart([{"month": "2026-11", "income": 5000, "expense": 2000}])
        self.assertIsNotNone(bar)

        prio_bar = build_priority_distribution_chart({"Urgent": 2, "High": 3, "Medium": 1, "Low": 0})
        self.assertIsNotNone(prio_bar)

    # 4. AI Service Tests
    def test_ai_fallback_and_memory(self):
        today = date.today().isoformat()
        yesterday = (date.today() - timedelta(days=1)).isoformat()
        create_task("Overdue Pitch Deck", "High", yesterday)
        add_transaction("Expense", "Food & Dining", 45.0, today, "Dinner")
        create_habit("Workout")

        # Test fallback responses
        resp_overdue = send_chat_message("What tasks are overdue?", session_id="test_sess")
        self.assertIn("overdue", resp_overdue.lower())
        self.assertIn("Overdue Pitch Deck", resp_overdue)

        resp_finance = send_chat_message("How much did I spend this month?", session_id="test_sess")
        self.assertIn("45.00", resp_finance)

        # Verify chat history persistence
        history = get_chat_history(session_id="test_sess")
        self.assertGreaterEqual(len(history), 4)  # 2 user msgs + 2 assistant msgs

        # Test clear chat
        cleared = clear_chat_history(session_id="test_sess")
        self.assertTrue(cleared)
        self.assertEqual(len(get_chat_history(session_id="test_sess")), 0)


if __name__ == "__main__":
    unittest.main()
