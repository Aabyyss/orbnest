"""
Unit & Integration Test Suite for Core Services
Validates TaskService, ExpenseService, and HabitService.
"""

import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

# Add project root to sys.path
BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from database.schema import init_db
from database.connection import db_session
from services.task_service import (
    create_task,
    get_all_tasks,
    get_task_by_id,
    update_task,
    mark_task_status,
    delete_task,
    get_overdue_tasks,
    get_task_metrics,
)
from services.expense_service import (
    add_transaction,
    get_transactions,
    delete_transaction,
    get_financial_summary,
    get_spending_by_category,
    suggest_category_from_description,
)
from services.habit_service import (
    create_habit,
    get_habits,
    toggle_habit_log,
    log_habit_progress,
    get_habit_streak,
    get_weekly_matrix,
    get_habit_metrics,
    delete_habit,
)


class TestCoreServices(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """Ensure schema is initialized before running tests."""
        init_db()

    def setUp(self):
        """Clear test data between test cases to ensure isolation."""
        with db_session() as conn:
            conn.execute("DELETE FROM habit_logs;")
            conn.execute("DELETE FROM habits;")
            conn.execute("DELETE FROM expenses;")
            conn.execute("DELETE FROM tasks;")

    # ==========================================
    # TASK SERVICE TESTS
    # ==========================================
    def test_task_creation_and_retrieval(self):
        today = date.today().isoformat()
        t_id = create_task(title="Deploy Command Center", priority="Urgent", due_date=today, description="Production build")
        self.assertIsInstance(t_id, int)

        task = get_task_by_id(t_id)
        self.assertIsNotNone(task)
        self.assertEqual(task["title"], "Deploy Command Center")
        self.assertEqual(task["priority"], "Urgent")
        self.assertEqual(task["status"], "Pending")
        self.assertFalse(task["is_overdue"])

    def test_task_overdue_detection(self):
        yesterday = (date.today() - timedelta(days=2)).isoformat()
        t_id = create_task(title="Past Due Task", priority="High", due_date=yesterday)
        
        overdues = get_overdue_tasks()
        self.assertTrue(any(t["id"] == t_id for t in overdues))

        # Once completed, it should no longer be overdue
        mark_task_status(t_id, "Completed")
        overdues_after = get_overdue_tasks()
        self.assertFalse(any(t["id"] == t_id for t in overdues_after))

    def test_task_validation_errors(self):
        with self.assertRaises(ValueError):
            create_task(title="   ", priority="Low", due_date="2026-01-01")
        with self.assertRaises(ValueError):
            create_task(title="Valid", priority="NonExistentPriority", due_date="2026-01-01")
        with self.assertRaises(ValueError):
            create_task(title="Valid", priority="Low", due_date="not-a-date")

    def test_task_metrics_aggregation(self):
        today = date.today().isoformat()
        create_task("Task 1", "Low", today)
        t2 = create_task("Task 2", "High", today)
        mark_task_status(t2, "Completed")

        metrics = get_task_metrics()
        self.assertEqual(metrics["total"], 2)
        self.assertEqual(metrics["completed"], 1)
        self.assertEqual(metrics["pending"], 1)
        self.assertEqual(metrics["completion_rate"], 50.0)

    # ==========================================
    # EXPENSE SERVICE TESTS
    # ==========================================
    def test_expense_creation_and_financial_summary(self):
        today = date.today().isoformat()
        cur_month = date.today().strftime("%Y-%m")

        add_transaction(trans_type="Income", category="Salary", amount=5000.0, date_str=today, description="Monthly paycheck")
        add_transaction(trans_type="Expense", category="Housing", amount=1500.0, date_str=today, description="Rent payment")
        add_transaction(trans_type="Expense", category="Food & Dining", amount=300.0, date_str=today, description="Supermarket groceries")

        summary = get_financial_summary(cur_month)
        self.assertEqual(summary["monthly_income"], 5000.0)
        self.assertEqual(summary["monthly_expense"], 1800.0)
        self.assertEqual(summary["monthly_net"], 3200.0)
        self.assertAlmostEqual(summary["savings_rate"], 64.0, places=1)

    def test_category_suggestion(self):
        self.assertEqual(suggest_category_from_description("Whole foods grocery trip"), "Food & Dining")
        self.assertEqual(suggest_category_from_description("Uber ride to airport"), "Transportation")
        self.assertEqual(suggest_category_from_description("Netflix monthly subscription"), "Entertainment")
        self.assertEqual(suggest_category_from_description("Miscellaneous unknown transaction"), "Other")

    def test_spending_by_category(self):
        today = date.today().isoformat()
        cur_month = date.today().strftime("%Y-%m")
        add_transaction("Expense", "Food & Dining", 200.0, today)
        add_transaction("Expense", "Food & Dining", 100.0, today)
        add_transaction("Expense", "Transportation", 100.0, today)

        breakdown = get_spending_by_category(cur_month)
        self.assertEqual(len(breakdown), 2)
        # Food & Dining should be 300 (75%), Transportation 100 (25%)
        food = next(b for b in breakdown if b["category"] == "Food & Dining")
        self.assertEqual(food["amount"], 300.0)
        self.assertEqual(food["percentage"], 75.0)

    # ==========================================
    # HABIT SERVICE TESTS
    # ==========================================
    def test_habit_creation_and_toggling(self):
        today = date.today().isoformat()
        h_id = create_habit("Morning Meditation", "15 minutes mindfulness")
        
        # Initial state: not completed today
        metrics_before = get_habit_metrics()
        self.assertEqual(metrics_before["completed_today"], 0)

        # Toggle on
        is_done = toggle_habit_log(h_id, today)
        self.assertTrue(is_done)
        metrics_after = get_habit_metrics()
        self.assertEqual(metrics_after["completed_today"], 1)

        # Toggle off
        is_done_again = toggle_habit_log(h_id, today)
        self.assertFalse(is_done_again)
        metrics_final = get_habit_metrics()
        self.assertEqual(metrics_final["completed_today"], 0)

    def test_habit_streak_calculation(self):
        h_id = create_habit("Daily Coding Practice")
        today = date.today()
        d0 = today.isoformat()
        d1 = (today - timedelta(days=1)).isoformat()
        d2 = (today - timedelta(days=2)).isoformat()

        # Log 3 consecutive days: today, yesterday, 2 days ago
        log_habit_progress(h_id, d2, 1)
        log_habit_progress(h_id, d1, 1)
        log_habit_progress(h_id, d0, 1)

        streak = get_habit_streak(h_id)
        self.assertEqual(streak["current_streak"], 3)
        self.assertEqual(streak["longest_streak"], 3)

    def test_weekly_matrix(self):
        h_id = create_habit("Hydration 2L")
        today = date.today().isoformat()
        toggle_habit_log(h_id, today)

        matrix = get_weekly_matrix()
        self.assertEqual(len(matrix["dates"]), 7)
        self.assertEqual(len(matrix["habits"]), 1)
        self.assertTrue(matrix["habits"][0]["history"][-1])  # Today is the last element and completed


if __name__ == "__main__":
    unittest.main()
