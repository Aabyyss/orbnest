"""Tests for the tray reminder engine (no Streamlit, no real accounts)."""

import sqlite3
import tempfile
import unittest
from datetime import date, datetime, time
from pathlib import Path

import database.auth as auth
from database.connection import set_active_db
from database.schema import init_db


class TempAccountsTest(unittest.TestCase):
    def setUp(self):
        self._tmp = Path(tempfile.mkdtemp(prefix="orbnest-tray-"))
        self._originals = (auth.AUTH_DB_PATH, auth.USERS_DIR)
        auth.AUTH_DB_PATH = self._tmp / "auth.db"
        auth.USERS_DIR = self._tmp / "users"
        auth.USERS_DIR.mkdir(parents=True, exist_ok=True)
        self.db_path = auth.USERS_DIR / "tester-0000db.db"
        set_active_db(self.db_path)
        init_db()

    def tearDown(self):
        auth.AUTH_DB_PATH, auth.USERS_DIR = self._originals


def at(day: date, hour: int = 10, minute: int = 0) -> datetime:
    return datetime.combine(day, time(hour, minute))


class TestHydrationReminders(TempAccountsTest):
    def test_a_due_reminder_is_handed_out_once(self):
        from services import hydration_service as hydration
        from services import reminder_engine

        now = at(date(2026, 4, 6), 10)
        hydration.remind_now(now)

        first = reminder_engine.collect_reminders(self.db_path, "Tester", now)
        kinds = [item["kind"] for item in first]
        self.assertIn("hydration", kinds)

        water = next(item for item in first if item["kind"] == "hydration")
        self.assertIn("Time for water", water["title"])
        self.assertIn("ml today", water["message"])
        self.assertEqual(water["account"], "Tester")

        # The schedule moved forward, so the next check is silent.
        second = reminder_engine.collect_reminders(self.db_path, "Tester", now)
        self.assertFalse([item for item in second if item["kind"] == "hydration"])

    def test_quiet_hours_suppress_everything(self):
        from services import hydration_service as hydration
        from services import reminder_engine

        now = at(date(2026, 4, 6), 23)
        hydration.remind_now(now)
        reminders = reminder_engine.collect_reminders(self.db_path, "Tester", now)
        self.assertEqual(reminders, [])

    def test_an_unmigrated_account_is_safe(self):
        from services import reminder_engine

        legacy = self._tmp / "legacy.db"
        conn = sqlite3.connect(str(legacy))
        conn.execute("CREATE TABLE placeholder (id INTEGER)")
        conn.commit()
        conn.close()

        self.assertEqual(reminder_engine.collect_reminders(legacy, "Legacy", at(date(2026, 4, 6))), [])


class TestTaskDigest(TempAccountsTest):
    def _add_task(self, title: str, due: str, status: str = "Pending") -> None:
        with sqlite3.connect(str(self.db_path)) as conn:
            conn.execute(
                "INSERT INTO tasks (title, description, priority, status, due_date, created_at) "
                "VALUES (?, '', 'High', ?, ?, ?)",
                (title, status, due, datetime.now().isoformat()),
            )
            conn.commit()

    def test_digest_lists_overdue_and_due_today_once_per_day(self):
        from services import reminder_engine

        day = date(2026, 4, 6)
        self._add_task("Pay rent", "2026-04-01")
        self._add_task("Submit report", "2026-04-06")
        self._add_task("Old finished thing", "2026-04-02", status="Completed")

        reminders = reminder_engine.collect_reminders(self.db_path, "Tester", at(day, 9))
        digest = [item for item in reminders if item["kind"] == "tasks"]
        self.assertEqual(len(digest), 1)
        self.assertEqual(digest[0]["level"], "danger")
        self.assertIn("Pay rent", digest[0]["message"])
        self.assertIn("Submit report", digest[0]["message"])
        self.assertNotIn("Old finished thing", digest[0]["message"])

        again = reminder_engine.collect_reminders(self.db_path, "Tester", at(day, 11))
        self.assertFalse([item for item in again if item["kind"] == "tasks"])

        tomorrow = reminder_engine.collect_reminders(self.db_path, "Tester", at(date(2026, 4, 7), 9))
        self.assertTrue([item for item in tomorrow if item["kind"] == "tasks"])

    def test_digest_waits_for_its_hour(self):
        from services import reminder_engine

        self._add_task("Morning thing", "2026-04-06")
        early = reminder_engine.collect_reminders(self.db_path, "Tester", at(date(2026, 4, 6), 6))
        self.assertFalse([item for item in early if item["kind"] == "tasks"])

        late = reminder_engine.collect_reminders(self.db_path, "Tester", at(date(2026, 4, 6), 9))
        self.assertTrue([item for item in late if item["kind"] == "tasks"])

    def test_digest_hour_is_configurable(self):
        from services import reminder_engine

        self._add_task("Mid-morning thing", "2026-04-06")
        reminder_engine.set_digest_hour(10)
        early = reminder_engine.collect_reminders(self.db_path, "Tester", at(date(2026, 4, 6), 9))
        self.assertFalse([item for item in early if item["kind"] == "tasks"])
        reminders = reminder_engine.collect_reminders(self.db_path, "Tester", at(date(2026, 4, 6), 10))
        self.assertTrue([item for item in reminders if item["kind"] == "tasks"])
        with self.assertRaises(ValueError):
            reminder_engine.set_digest_hour(24)

    def test_completed_and_archived_tasks_are_ignored(self):
        from services import reminder_engine

        self._add_task("Archive me", "2026-04-01")
        with sqlite3.connect(str(self.db_path)) as conn:
            conn.execute("UPDATE tasks SET archived_at = ? WHERE title = 'Archive me'", (datetime.now().isoformat(),))
            conn.commit()
        reminders = reminder_engine.collect_reminders(self.db_path, "Tester", at(date(2026, 4, 6), 9))
        self.assertEqual([item for item in reminders if item["kind"] == "tasks"], [])


class TestAccounts(TempAccountsTest):
    def test_list_accounts_uses_display_names(self):
        from database import auth as auth_module
        from services import reminder_engine

        auth_module.init_auth_db()
        with sqlite3.connect(str(auth.AUTH_DB_PATH)) as conn:
            conn.execute(
                "INSERT INTO users (username, display_name, salt, password_hash, created_at) "
                "VALUES ('tester', 'Tester Person', 's', 'h', ?)",
                (datetime.now().isoformat(),),
            )
            conn.commit()

        # The account file has to sit at the canonical name the auth store expects.
        canonical = auth_module.user_db_path("tester")
        set_active_db(canonical)
        init_db()

        accounts = reminder_engine.list_accounts()
        self.assertTrue(any(item["label"] == "Tester Person" for item in accounts))
        self.assertTrue(all(Path(item["path"]).exists() for item in accounts))

    def test_collect_all_covers_every_account(self):
        from services import hydration_service as hydration
        from services import reminder_engine

        now = at(date(2026, 4, 6))
        hydration.remind_now(now)

        second = auth.USERS_DIR / "second-1111ab.db"
        set_active_db(second)
        init_db()
        hydration.remind_now(now)

        reminders = reminder_engine.collect_all(now=now)
        accounts = {item["account"] for item in reminders if item["kind"] == "hydration"}
        self.assertGreaterEqual(len(accounts), 2)


class TestToastRendering(unittest.TestCase):
    def test_payload_escapes_markup(self):
        sys_path = Path(__file__).resolve().parent.parent
        import sys

        if str(sys_path) not in sys.path:
            sys.path.insert(0, str(sys_path))
        from tools.tray_agent import toast_payload

        payload = toast_payload("Water & <focus>", "5 < 6 > 4")
        self.assertIn("Water &amp; &lt;focus&gt;", payload)
        self.assertIn("5 &lt; 6 &gt; 4", payload)
        self.assertTrue(payload.startswith("<toast>"))
