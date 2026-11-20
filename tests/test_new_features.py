"""
Tests for migrations, backups, recurring commitments, the Today agenda,
preferences and the new auth helpers.

Every test builds its own throwaway database so the real user data is never
touched.
"""

import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

import database.auth as auth
from database.connection import set_active_db
from database.migrations import LATEST_VERSION, current_version, run_migrations
from database.schema import init_db


class TempDatabaseTest(unittest.TestCase):
    """Points the services at a temporary SQLite file for every test."""

    def setUp(self):
        self._tmp = Path(tempfile.mkdtemp(prefix="orbnest-test-"))
        self._originals = (auth.AUTH_DB_PATH, auth.USERS_DIR)
        auth.AUTH_DB_PATH = self._tmp / "auth.db"
        auth.USERS_DIR = self._tmp / "users"
        self.db_path = self._tmp / "account.db"
        set_active_db(self.db_path)
        init_db()

    def tearDown(self):
        auth.AUTH_DB_PATH, auth.USERS_DIR = self._originals


class TestMigrations(TempDatabaseTest):
    def test_database_reaches_latest_version(self):
        import sqlite3

        conn = sqlite3.connect(str(self.db_path))
        try:
            self.assertEqual(current_version(conn), LATEST_VERSION)
        finally:
            conn.close()

    def test_running_migrations_twice_is_safe(self):
        import sqlite3

        init_db()
        init_db()
        conn = sqlite3.connect(str(self.db_path))
        try:
            self.assertEqual(run_migrations(conn), LATEST_VERSION)
            columns = [row[1] for row in conn.execute("PRAGMA table_info(study_sessions)")]
            self.assertIn("task_id", columns)
        finally:
            conn.close()

    def test_recurring_table_exists(self):
        import sqlite3

        conn = sqlite3.connect(str(self.db_path))
        try:
            names = {
                row[0]
                for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
            }
        finally:
            conn.close()
        self.assertIn("recurring_rules", names)
        self.assertIn("app_settings", names)


class TestRecurring(TempDatabaseTest):
    def test_daily_rule_creates_one_task_per_day(self):
        from services.recurring_service import create_rule, materialise_due
        from services.task_service import get_all_tasks

        start = date.today() - timedelta(days=2)
        create_rule("task", "Daily standup", "Daily", start_date=start.isoformat())

        created = materialise_due()
        self.assertEqual(created["tasks"], 3)
        self.assertEqual(len(get_all_tasks()), 3)

        # Running again must not duplicate anything
        again = materialise_due()
        self.assertEqual(again["tasks"], 0)
        self.assertEqual(len(get_all_tasks()), 3)

    def test_monthly_expense_rule_creates_an_expense(self):
        from services.expense_service import get_transactions
        from services.recurring_service import create_rule, materialise_due

        start = date.today() - timedelta(days=35)
        create_rule(
            "expense",
            "Rent",
            "Monthly",
            start_date=start.isoformat(),
            category="Housing",
            amount=50000,
        )
        created = materialise_due()
        self.assertGreaterEqual(created["expenses"], 1)
        rows = get_transactions(trans_type="Expense")
        self.assertTrue(any(row["category"] == "Housing" for row in rows))

    def test_paused_rule_does_not_materialise(self):
        from services.recurring_service import create_rule, materialise_due, set_rule_active

        rule_id = create_rule("task", "Paused thing", "Daily")
        set_rule_active(rule_id, False)
        self.assertEqual(materialise_due()["tasks"], 0)

    def test_expense_rule_requires_an_amount(self):
        from services.recurring_service import create_rule

        with self.assertRaises(ValueError):
            create_rule("expense", "No amount", "Monthly")


class TestAgenda(TempDatabaseTest):
    def test_agenda_collects_todays_work(self):
        from services.agenda_service import build_today_agenda
        from services.task_service import create_task

        create_task("Due today", "High", date.today().isoformat())
        create_task("Overdue", "Urgent", (date.today() - timedelta(days=1)).isoformat())

        agenda = build_today_agenda()
        self.assertEqual(agenda["counts"]["due_today"], 1)
        self.assertEqual(agenda["counts"]["overdue"], 1)

    def test_calendar_export_is_valid_and_escapes_text(self):
        from services.agenda_service import build_calendar_ics
        from services.task_service import create_task

        create_task("Review, budget; plan", "Medium", date.today().isoformat())
        ics = build_calendar_ics()
        self.assertTrue(ics.startswith("BEGIN:VCALENDAR"))
        self.assertIn("END:VCALENDAR", ics)
        self.assertIn("BEGIN:VEVENT", ics)
        self.assertIn("Review\\, budget\\; plan", ics)


class TestBackup(TempDatabaseTest):
    def test_round_trip_restores_the_data(self):
        from services.backup_service import build_backup_bytes, restore_backup_bytes
        from services.task_service import create_task, get_all_tasks

        create_task("Keep me", "High", date.today().isoformat())
        archive = build_backup_bytes("bella")
        self.assertGreater(len(archive), 0)

        create_task("Added later", "Low", date.today().isoformat())
        self.assertEqual(len(get_all_tasks()), 2)

        restore_backup_bytes("bella", archive)
        titles = [t["title"] for t in get_all_tasks()]
        self.assertIn("Keep me", titles)
        self.assertNotIn("Added later", titles)

    def test_foreign_backup_is_refused(self):
        from services.backup_service import build_backup_bytes, restore_backup_bytes

        archive = build_backup_bytes("bella")
        with self.assertRaises(ValueError):
            restore_backup_bytes("someone-else", archive)

    def test_rejects_a_file_that_is_not_a_backup(self):
        from services.backup_service import restore_backup_bytes

        with self.assertRaises(Exception):
            restore_backup_bytes("bella", b"not a zip file")


class TestPreferences(TempDatabaseTest):
    def test_currency_defaults_to_pkr_and_can_change(self):
        from services.expense_service import format_currency
        from services.preferences import get_currency, set_currency

        self.assertEqual(get_currency(), "PKR")
        self.assertTrue(format_currency(1000).startswith("Rs."))

        set_currency("USD")
        self.assertEqual(get_currency(), "USD")
        self.assertEqual(format_currency(1000), "$1,000.00")

    def test_unknown_currency_is_rejected(self):
        from services.preferences import set_currency

        with self.assertRaises(ValueError):
            set_currency("EUR")


class TestFocusLink(TempDatabaseTest):
    def test_session_records_the_task_and_completes_it(self):
        from services.study_service import log_study_session
        from services.task_service import create_task, get_task_by_id, get_task_focus_minutes

        task_id = create_task("Write report", "High", date.today().isoformat())
        log_study_session("Writing", 45, task_id=task_id)

        self.assertEqual(get_task_focus_minutes().get(task_id), 45)
        self.assertEqual(get_task_by_id(task_id)["status"], "Completed")

    def test_session_without_a_task_still_logs(self):
        from services.study_service import log_study_session

        self.assertGreater(log_study_session("Reading", 25), 0)


class TestAuthHelpers(unittest.TestCase):
    def setUp(self):
        self._tmp = Path(tempfile.mkdtemp(prefix="orbnest-auth-"))
        self._originals = (auth.AUTH_DB_PATH, auth.USERS_DIR)
        auth.AUTH_DB_PATH = self._tmp / "auth.db"
        auth.USERS_DIR = self._tmp / "users"
        auth.init_auth_db()

    def tearDown(self):
        auth.AUTH_DB_PATH, auth.USERS_DIR = self._originals

    def test_lockout_after_repeated_failures(self):
        auth.create_user("throttle", "secret123")
        for _ in range(auth.MAX_LOGIN_FAILURES):
            self.assertIsNone(auth.verify_user_throttled("throttle", "wrong"))

        with self.assertRaises(ValueError):
            auth.verify_user_throttled("throttle", "secret123")

        auth.clear_login_failures("throttle")
        self.assertIsNotNone(auth.verify_user_throttled("throttle", "secret123"))

    def test_sign_out_everywhere_revokes_all_tokens(self):
        auth.create_user("multi", "secret123")
        first = auth.create_session("multi")
        second = auth.create_session("multi")

        self.assertEqual(auth.delete_all_sessions("multi"), 2)
        self.assertIsNone(auth.resolve_session(first))
        self.assertIsNone(auth.resolve_session(second))

    def test_reset_password_works_without_the_old_one(self):
        auth.create_user("recover", "oldpass1")
        token = auth.create_session("recover")

        auth.reset_password("recover", "newpass1")
        self.assertIsNone(auth.verify_user("recover", "oldpass1"))
        self.assertIsNotNone(auth.verify_user("recover", "newpass1"))
        self.assertIsNone(auth.resolve_session(token))

    def test_reset_rejects_unknown_account(self):
        with self.assertRaises(ValueError):
            auth.reset_password("ghost", "newpass1")


if __name__ == "__main__":
    unittest.main()
