"""Tests for cross-module pattern insights."""

import sqlite3
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path

import database.auth as auth
from database.connection import set_active_db
from database.schema import init_db


class InsightsTest(unittest.TestCase):
    def setUp(self):
        self._tmp = Path(tempfile.mkdtemp(prefix="orbnest-insights-"))
        self._originals = (auth.AUTH_DB_PATH, auth.USERS_DIR)
        auth.AUTH_DB_PATH = self._tmp / "auth.db"
        auth.USERS_DIR = self._tmp / "users"
        self.db = self._tmp / "account.db"
        set_active_db(self.db)
        init_db()

    def tearDown(self):
        auth.AUTH_DB_PATH, auth.USERS_DIR = self._originals

    def add_focus(self, day, minutes):
        with sqlite3.connect(str(self.db)) as conn:
            conn.execute(
                "INSERT INTO study_sessions (subject, duration_minutes, session_type, partner_type, notes, date, created_at) "
                "VALUES ('Math', ?, 'Pomodoro', 'Rabbit', '', ?, ?)",
                (minutes, day.isoformat(), datetime.now().isoformat()),
            )
            conn.commit()

    def add_habit(self, name, day):
        with sqlite3.connect(str(self.db)) as conn:
            cursor = conn.execute(
                "INSERT INTO habits (name, description, frequency, target_count, created_at, is_active) "
                "VALUES (?, '', 'Daily', 1, ?, 1)",
                (name, datetime.now().isoformat()),
            )
            conn.execute(
                "INSERT INTO habit_logs (habit_id, date, completed_count, notes, created_at) "
                "VALUES (?, ?, 1, '', ?)",
                (cursor.lastrowid, day.isoformat(), datetime.now().isoformat()),
            )
            conn.commit()

    def test_no_insights_without_history(self):
        from services.insights_service import patterns

        self.assertEqual(patterns(days=56), [])

    def test_focus_days_show_more_habit_checks(self):
        from services.insights_service import patterns

        today = date.today()
        for offset in range(1, 25):
            day = today - timedelta(days=offset)
            if offset % 2 == 0:
                self.add_focus(day, 60)
                self.add_habit("Read", day)
                self.add_habit("Walk", day)
            else:
                # A quiet day still counts as history but no habits.
                with sqlite3.connect(str(self.db)) as conn:
                    now = datetime.now().isoformat()
                    conn.execute(
                        "INSERT INTO tasks (title, description, priority, status, due_date, created_at, completed_at) "
                        "VALUES ('Tick', '', 'Low', 'Completed', ?, ?, ?)",
                        (day.isoformat(), now, day.isoformat()),
                    )
                    conn.commit()

        found = {item["key"] for item in patterns(days=56)}
        self.assertIn("focus_habits", found)

    def test_series_covers_every_day(self):
        from services.insights_service import daily_series

        series = daily_series(days=14)
        self.assertEqual(len(series), 14)
        self.assertEqual(series[-1]["date"], date.today().isoformat())
