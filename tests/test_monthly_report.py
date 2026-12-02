"""Tests for the monthly review and its printable HTML report."""

import sqlite3
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

import database.auth as auth
from database.connection import set_active_db
from database.schema import init_db


class MonthlyReportTest(unittest.TestCase):
    def setUp(self):
        self._tmp = Path(tempfile.mkdtemp(prefix="orbnest-month-"))
        self._originals = (auth.AUTH_DB_PATH, auth.USERS_DIR)
        auth.AUTH_DB_PATH = self._tmp / "auth.db"
        auth.USERS_DIR = self._tmp / "users"
        self.db = self._tmp / "account.db"
        set_active_db(self.db)
        init_db()

        today = date.today()
        self.month = today.strftime("%Y-%m")
        now = datetime.now().isoformat()
        with sqlite3.connect(str(self.db)) as conn:
            conn.execute(
                "INSERT INTO tasks (title, description, priority, status, due_date, created_at, completed_at) "
                "VALUES ('Ship report', '', 'High', 'Completed', ?, ?, ?)",
                (today.isoformat(), now, now),
            )
            conn.execute(
                "INSERT INTO expenses (type, category, amount, date, description, created_at) "
                "VALUES ('Expense', 'Food & Dining', 1200, ?, 'Lunch', ?)",
                (today.isoformat(), now),
            )
            conn.execute(
                "INSERT INTO expenses (type, category, amount, date, description, created_at) "
                "VALUES ('Income', 'Salary', 50000, ?, 'Salary', ?)",
                (today.isoformat(), now),
            )
            conn.execute(
                "INSERT INTO hydration_logs (amount_ml, logged_at, date) VALUES (2000, ?, ?)",
                (now, today.isoformat()),
            )
            conn.commit()

    def tearDown(self):
        auth.AUTH_DB_PATH, auth.USERS_DIR = self._originals

    def test_totals_come_from_the_account(self):
        from services.review_service import build_monthly_review

        review = build_monthly_review()
        self.assertEqual(review["month"], self.month)
        self.assertEqual(review["tasks_done"], 1)
        self.assertEqual(review["expense"], 1200)
        self.assertEqual(review["income"], 50000)
        self.assertEqual(review["net"], 48800)
        self.assertEqual(review["water_total_ml"], 2000)
        self.assertEqual(review["water_days_met"], 1)
        self.assertEqual(len(review["series"]), review["days"])

    def test_explicit_month_is_accepted(self):
        from services.review_service import build_monthly_review

        review = build_monthly_review("2026-01")
        self.assertEqual(review["month"], "2026-01")
        self.assertEqual(review["start"], "2026-01-01")
        self.assertEqual(review["end"], "2026-01-31")
        with self.assertRaises(ValueError):
            build_monthly_review("nonsense")

    def test_html_is_self_contained(self):
        from services.review_service import build_monthly_review, monthly_report_html

        html = monthly_report_html(build_monthly_review(), "PKR")
        self.assertTrue(html.startswith("<!doctype html>"))
        self.assertIn("Monthly review", html)
        self.assertIn("Rs. 48,800", html)
        self.assertNotIn("http://", html)
        self.assertNotIn("https://", html)
