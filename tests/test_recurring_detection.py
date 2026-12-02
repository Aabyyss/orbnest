"""Tests for detecting repeated transactions."""

import sqlite3
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path

import database.auth as auth
from database.connection import set_active_db
from database.schema import init_db


class RecurringDetectionTest(unittest.TestCase):
    def setUp(self):
        self._tmp = Path(tempfile.mkdtemp(prefix="orbnest-detect-"))
        self._originals = (auth.AUTH_DB_PATH, auth.USERS_DIR)
        auth.AUTH_DB_PATH = self._tmp / "auth.db"
        auth.USERS_DIR = self._tmp / "users"
        self.db = self._tmp / "account.db"
        set_active_db(self.db)
        init_db()

    def tearDown(self):
        auth.AUTH_DB_PATH, auth.USERS_DIR = self._originals

    def add(self, description, amount, day, category="Entertainment"):
        with sqlite3.connect(str(self.db)) as conn:
            conn.execute(
                "INSERT INTO expenses (type, category, amount, date, description, created_at) "
                "VALUES ('Expense', ?, ?, ?, ?, ?)",
                (category, amount, day.isoformat(), description, datetime.now().isoformat()),
            )
            conn.commit()

    def test_monthly_subscription_is_detected(self):
        from services.recurring_detection import detect_recurring

        base = date.today().replace(day=1) - timedelta(days=62)
        for offset in range(3):
            self.add("Netflix subscription", 1200, base + timedelta(days=30 * offset))

        found = detect_recurring()
        netflix = [item for item in found if "Netflix" in item["title"]]
        self.assertEqual(len(netflix), 1)
        self.assertEqual(netflix[0]["frequency"], "Monthly")
        self.assertEqual(netflix[0]["amount"], 1200)
        self.assertEqual(netflix[0]["occurrences"], 3)

    def test_one_off_purchases_are_ignored(self):
        from services.recurring_detection import detect_recurring

        today = date.today()
        self.add("Coffee", 300, today - timedelta(days=40), "Food & Dining")
        self.add("Coffee", 950, today - timedelta(days=12), "Food & Dining")
        self.add("Coffee", 120, today - timedelta(days=2), "Food & Dining")
        self.assertEqual(detect_recurring(), [])

    def test_amounts_must_be_close(self):
        from services.recurring_detection import detect_recurring

        base = date.today() - timedelta(days=60)
        self.add("Gym membership", 500, base)
        self.add("Gym membership", 5000, base + timedelta(days=30))
        self.add("Gym membership", 500, base + timedelta(days=60))
        self.assertEqual(detect_recurring(), [])

    def test_tracking_creates_an_active_rule(self):
        from services.recurring_detection import detect_recurring, track_as_rule
        from services.recurring_service import list_rules

        base = date.today() - timedelta(days=90)
        for offset in range(3):
            self.add("Spotify premium", 450, base + timedelta(days=30 * offset))

        candidate = detect_recurring()[0]
        rule_id = track_as_rule(candidate)
        self.assertGreater(rule_id, 0)

        rules = list_rules(active_only=True)
        self.assertTrue(any(rule["title"] == "Spotify premium" for rule in rules))
        # A tracked item is no longer suggested.
        self.assertEqual(detect_recurring(), [])
