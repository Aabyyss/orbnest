"""Tests for natural-language quick capture."""

import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

import database.auth as auth
from database.connection import set_active_db
from database.schema import init_db

TODAY = date(2026, 4, 6)  # a Monday


class TempDatabaseTest(unittest.TestCase):
    def setUp(self):
        self._tmp = Path(tempfile.mkdtemp(prefix="orbnest-capture-"))
        self._originals = (auth.AUTH_DB_PATH, auth.USERS_DIR)
        auth.AUTH_DB_PATH = self._tmp / "auth.db"
        auth.USERS_DIR = self._tmp / "users"
        set_active_db(self._tmp / "account.db")
        init_db()

    def tearDown(self):
        auth.AUTH_DB_PATH, auth.USERS_DIR = self._originals


class TestParsing(TempDatabaseTest):
    def parse(self, text):
        from services.quick_capture import parse

        return parse(text, TODAY)

    def test_expense_uses_the_keyword_category(self):
        parsed = self.parse("spent 1,400 on groceries")
        self.assertEqual(parsed["kind"], "expense")
        self.assertEqual(parsed["fields"]["amount"], 1400.0)
        self.assertEqual(parsed["fields"]["category"], "Food & Dining")
        self.assertIn("groceries", parsed["fields"]["description"].lower())
        self.assertEqual(parsed["fields"]["date"], TODAY.isoformat())

    def test_income_is_recognised(self):
        parsed = self.parse("income 5,000 salary")
        self.assertEqual(parsed["kind"], "income")
        self.assertEqual(parsed["fields"]["amount"], 5000.0)
        self.assertEqual(parsed["fields"]["category"], "Salary")

    def test_task_reads_day_priority_and_title(self):
        parsed = self.parse("task pay rent fri !urgent")
        self.assertEqual(parsed["kind"], "task")
        self.assertEqual(parsed["fields"]["due_date"], "2026-04-10")
        self.assertEqual(parsed["fields"]["priority"], "Urgent")
        self.assertEqual(parsed["fields"]["title"], "Pay rent")

    def test_task_understands_relative_days(self):
        self.assertEqual(self.parse("todo call mom tomorrow")["fields"]["due_date"], "2026-04-07")
        self.assertEqual(self.parse("todo file taxes 2026-05-01")["fields"]["due_date"], "2026-05-01")

    def test_water_accepts_ml_and_bare_glass(self):
        self.assertEqual(self.parse("water 300")["fields"]["amount_ml"], 300)
        self.assertEqual(self.parse("drank 250ml")["fields"]["amount_ml"], 250)
        self.assertIsNone(self.parse("water")["fields"]["amount_ml"])

    def test_focus_reads_minutes_and_subject(self):
        parsed = self.parse("focus 45 math")
        self.assertEqual(parsed["kind"], "focus")
        self.assertEqual(parsed["fields"]["minutes"], 45)
        self.assertEqual(parsed["fields"]["subject"], "Math")

    def test_unknown_text_raises_a_helpful_error(self):
        from services.quick_capture import CaptureError, parse

        with self.assertRaises(CaptureError):
            parse("blah blah", TODAY)
        with self.assertRaises(CaptureError):
            parse("", TODAY)
        with self.assertRaises(CaptureError):
            parse("focus soon", TODAY)


class TestCommit(TempDatabaseTest):
    def test_commit_writes_the_right_records(self):
        import sqlite3

        from services import quick_capture

        result = quick_capture.capture("spent 250 on fuel", TODAY)
        self.assertTrue(result["ok"])
        self.assertEqual(result["view"], "Expenses")

        quick_capture.capture("task water the plants today", TODAY)
        quick_capture.capture("water 300", TODAY)
        quick_capture.capture("focus 30 math")

        with sqlite3.connect(str(self._tmp / "account.db")) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM expenses").fetchone()[0], 1)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM tasks").fetchone()[0], 1)
            self.assertEqual(
                conn.execute("SELECT COALESCE(SUM(amount_ml), 0) FROM hydration_logs").fetchone()[0], 300
            )
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM study_sessions").fetchone()[0], 1)

    def test_water_uses_the_configured_glass_when_no_amount_is_given(self):
        import sqlite3

        from services import quick_capture

        quick_capture.capture("water")
        with sqlite3.connect(str(self._tmp / "account.db")) as conn:
            amount = conn.execute("SELECT amount_ml FROM hydration_logs").fetchone()[0]
        self.assertEqual(amount, 250)
