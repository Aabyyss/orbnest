"""
Tests for hydration reminders and the water log.

The clock is passed in explicitly everywhere, so the interval, quiet hours and
streaks are checked without sleeping or waiting for a real two hours.
"""

import tempfile
import unittest
from datetime import date, datetime, time, timedelta
from pathlib import Path

import database.auth as auth
from database.connection import set_active_db
from database.migrations import LATEST_VERSION
from database.schema import init_db


class TempDatabaseTest(unittest.TestCase):
    def setUp(self):
        self._tmp = Path(tempfile.mkdtemp(prefix="orbnest-hydration-"))
        self._originals = (auth.AUTH_DB_PATH, auth.USERS_DIR)
        auth.AUTH_DB_PATH = self._tmp / "auth.db"
        auth.USERS_DIR = self._tmp / "users"
        set_active_db(self._tmp / "account.db")
        init_db()

    def tearDown(self):
        auth.AUTH_DB_PATH, auth.USERS_DIR = self._originals


def at(day: date, hour: int = 9, minute: int = 0) -> datetime:
    return datetime.combine(day, time(hour, minute))


class TestHydrationDefaults(TempDatabaseTest):
    def test_defaults_follow_a_two_hour_cadence(self):
        from services import hydration_service as hydration

        settings = hydration.get_settings()
        self.assertTrue(settings["enabled"])
        self.assertEqual(settings["interval_minutes"], 120)
        self.assertEqual(settings["goal_ml"], 2000)
        self.assertEqual(settings["glass_ml"], 250)
        self.assertTrue(settings["quiet_hours"])
        self.assertEqual((settings["quiet_start"], settings["quiet_end"]), (22, 7))

    def test_schema_has_the_water_log(self):
        import sqlite3

        conn = sqlite3.connect(str(self._tmp / "account.db"))
        try:
            row = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'hydration_logs'"
            ).fetchone()
        finally:
            conn.close()
        self.assertIsNotNone(row)
        self.assertGreaterEqual(LATEST_VERSION, 4)


class TestWaterLog(TempDatabaseTest):
    def test_logging_accumulates_and_tracks_the_goal(self):
        from services import hydration_service as hydration

        day = date(2026, 3, 2)
        now = at(day)

        first = hydration.log_water(now=now)
        self.assertEqual(first["total_ml"], 250)
        self.assertEqual(first["remaining_ml"], 1750)
        self.assertEqual(first["percent"], 12)
        self.assertEqual(len(first["entries"]), 1)

        hydration.log_water(500, now=at(day, 10))
        state = hydration.progress(now=at(day, 11))
        self.assertEqual(state["total_ml"], 750)
        self.assertEqual(state["glasses"], 3)
        self.assertFalse(state["goal_met"])

        hydration.log_water(1500, now=at(day, 12))
        state = hydration.progress(now=at(day, 12))
        self.assertTrue(state["goal_met"])
        self.assertEqual(state["percent"], 100)
        self.assertEqual(state["remaining_ml"], 0)

    def test_undo_and_clear(self):
        from services import hydration_service as hydration

        day = date(2026, 3, 2)
        hydration.log_water(250, now=at(day, 9))
        hydration.log_water(300, now=at(day, 10))
        self.assertTrue(hydration.undo_last_log(day))
        self.assertEqual(hydration.total_ml(day), 250)
        self.assertEqual(hydration.reset_day(day), 1)
        self.assertEqual(hydration.total_ml(day), 0)
        self.assertFalse(hydration.undo_last_log(day))

    def test_a_drink_must_be_plausible(self):
        from services import hydration_service as hydration

        with self.assertRaises(ValueError):
            hydration.log_water(5)
        with self.assertRaises(ValueError):
            hydration.log_water(5000)


class TestReminders(TempDatabaseTest):
    def test_reminder_fires_once_per_interval(self):
        from services import hydration_service as hydration

        day = date(2026, 3, 2)
        hydration.log_water(now=at(day, 9))  # next due 11:00

        self.assertIsNone(hydration.pop_due_reminder(now=at(day, 10, 59)))
        reminder = hydration.pop_due_reminder(now=at(day, 11))
        self.assertIsNotNone(reminder)
        self.assertIn("250 of 2000 ml", reminder["message"])
        # The schedule moved on, so the same reminder is not repeated.
        self.assertIsNone(hydration.pop_due_reminder(now=at(day, 11, 1)))
        self.assertIsNotNone(hydration.pop_due_reminder(now=at(day, 13)))

    def test_snooze_pushes_the_reminder_back(self):
        from services import hydration_service as hydration

        day = date(2026, 3, 2)
        hydration.log_water(now=at(day, 9))
        hydration.snooze(30, now=at(day, 11))
        self.assertIsNone(hydration.pop_due_reminder(now=at(day, 11, 20)))
        self.assertIsNotNone(hydration.pop_due_reminder(now=at(day, 11, 30)))

    def test_quiet_hours_suppress_overnight_reminders(self):
        from services import hydration_service as hydration

        day = date(2026, 3, 2)
        self.assertTrue(hydration.in_quiet_hours(at(day, 23)))
        self.assertTrue(hydration.in_quiet_hours(at(day, 6, 30)))
        self.assertFalse(hydration.in_quiet_hours(at(day, 12)))

        hydration.log_water(now=at(day, 22, 30))  # next due 00:30
        self.assertIsNone(hydration.pop_due_reminder(now=at(day + timedelta(days=1), 0, 30)))
        self.assertIsNotNone(hydration.pop_due_reminder(now=at(day + timedelta(days=1), 7, 5)))

    def test_disabling_reminders_stops_notifications(self):
        from services import hydration_service as hydration

        day = date(2026, 3, 2)
        hydration.update_settings(enabled=False, now=at(day, 9))
        self.assertFalse(hydration.get_settings()["enabled"])
        self.assertIsNone(hydration.pop_due_reminder(now=at(day, 23)))
        self.assertIsNone(hydration.notification(now=at(day, 23)))
        self.assertEqual(hydration.next_reminder_label(now=at(day, 9)), "Paused")

        hydration.update_settings(enabled=True, now=at(day, 9))
        self.assertIsNotNone(hydration.get_settings()["next_reminder"])

    def test_remind_now_makes_the_next_check_fire(self):
        from services import hydration_service as hydration

        day = date(2026, 3, 2)
        hydration.log_water(now=at(day, 9))
        hydration.remind_now(now=at(day, 9, 30))
        self.assertIsNotNone(hydration.pop_due_reminder(now=at(day, 9, 30)))


class TestOptions(TempDatabaseTest):
    def test_options_persist_and_restart_the_clock(self):
        from services import hydration_service as hydration

        day = date(2026, 3, 2)
        hydration.update_settings(
            interval_minutes=60,
            goal_ml=3000,
            glass_ml=400,
            quiet_hours=False,
            quiet_start=21,
            quiet_end=6,
            now=at(day, 8),
        )
        settings = hydration.get_settings()
        self.assertEqual(settings["interval_minutes"], 60)
        self.assertEqual(settings["goal_ml"], 3000)
        self.assertEqual(settings["glass_ml"], 400)
        self.assertFalse(settings["quiet_hours"])
        self.assertEqual((settings["quiet_start"], settings["quiet_end"]), (21, 6))
        self.assertEqual(settings["next_reminder"], at(day, 9))
        self.assertIsNotNone(hydration.pop_due_reminder(now=at(day, 9)))

    def test_invalid_options_are_rejected(self):
        from services import hydration_service as hydration

        with self.assertRaises(ValueError):
            hydration.update_settings(interval_minutes=5)
        with self.assertRaises(ValueError):
            hydration.update_settings(goal_ml=200)
        with self.assertRaises(ValueError):
            hydration.update_settings(glass_ml=4000)
        with self.assertRaises(ValueError):
            hydration.update_settings(quiet_start=25)
        with self.assertRaises(ValueError):
            hydration.snooze(1)

        # Nothing was written by the rejected calls.
        settings = hydration.get_settings()
        self.assertEqual(settings["interval_minutes"], 120)
        self.assertEqual(settings["goal_ml"], 2000)

    def test_custom_interval_is_used(self):
        from services import hydration_service as hydration

        day = date(2026, 3, 2)
        hydration.update_settings(interval_minutes=45, now=at(day, 8))
        self.assertIsNone(hydration.pop_due_reminder(now=at(day, 8, 44)))
        self.assertIsNotNone(hydration.pop_due_reminder(now=at(day, 8, 45)))
        self.assertEqual(hydration.get_settings()["next_reminder"], at(day, 9, 30))


class TestStreaksAndHistory(TempDatabaseTest):
    def test_streak_counts_consecutive_days_at_goal(self):
        from services import hydration_service as hydration

        today = date(2026, 3, 5)
        for offset in (0, 1, 2):
            hydration.log_water(2000, now=at(today - timedelta(days=offset), 9))
        # Day 3 back is under target, so the streak stops at three.
        hydration.log_water(500, now=at(today - timedelta(days=3), 9))

        self.assertEqual(hydration.goal_streak(today), 3)
        self.assertEqual(hydration.progress(day=today, now=at(today, 12))["streak"], 3)

    def test_a_day_in_progress_does_not_break_the_streak(self):
        from services import hydration_service as hydration

        today = date(2026, 3, 5)
        hydration.log_water(2000, now=at(today - timedelta(days=1), 9))
        hydration.log_water(250, now=at(today, 8))
        self.assertEqual(hydration.goal_streak(today), 1)

    def test_history_covers_seven_days(self):
        from services import hydration_service as hydration

        today = date(2026, 3, 5)
        hydration.log_water(750, now=at(today, 9))
        history = hydration.daily_history(7, today)
        self.assertEqual(len(history), 7)
        self.assertEqual(history[-1]["date"], today.isoformat())
        self.assertEqual(history[-1]["total_ml"], 750)
        self.assertFalse(history[-1]["met"])
        self.assertEqual(history[0]["date"], (today - timedelta(days=6)).isoformat())


class TestNotification(TempDatabaseTest):
    def test_notification_mirrors_the_due_reminder(self):
        from services import hydration_service as hydration

        day = date(2026, 3, 2)
        hydration.log_water(1000, now=at(day, 9))

        self.assertIsNone(hydration.notification(now=at(day, 10)))
        note = hydration.notification(now=at(day, 12))
        self.assertIsNotNone(note)
        self.assertEqual(note["category"], "Health")
        self.assertEqual(note["view"], "Today")
        self.assertIn("Time to hydrate", note["title"])

        hydration.log_water(1000, now=at(day, 12, 5))
        done = hydration.notification(now=at(day, 12, 6))
        self.assertEqual(done["level"], "success")
        self.assertEqual(done["title"], "Hydration goal reached")

    def test_notification_engine_includes_hydration(self):
        from services import hydration_service as hydration
        from services.notification_service import get_active_notifications

        day = date(2026, 3, 2)
        # Log early in the day and then look at the same day's engine output.
        hydration.log_water(250, now=datetime.now())
        hydration.update_settings(
            interval_minutes=15,
            quiet_hours=False,
            now=datetime.now() - timedelta(minutes=30),
        )

        categories = {note["category"] for note in get_active_notifications()}
        self.assertIn("Health", categories)


class TestPauseAndGraceDays(TempDatabaseTest):
    def test_skip_today_pauses_until_tomorrow_morning(self):
        from services import hydration_service as hydration

        day = date(2026, 3, 2)
        now = at(day, 10)
        hydration.update_settings(quiet_hours=True, quiet_end=7, now=now)

        until = hydration.skip_today(now)
        self.assertEqual(until.date(), day + timedelta(days=1))
        self.assertIsNone(hydration.pop_due_reminder(now))
        self.assertIsNone(hydration.pop_due_reminder(at(day, 20)))
        # The next morning the schedule is live again.
        hydration.remind_now(at(day + timedelta(days=1), 9))
        self.assertIsNotNone(hydration.pop_due_reminder(at(day + timedelta(days=1), 9)))

    def test_a_grace_day_bridges_one_missed_day(self):
        from services import hydration_service as hydration

        restored = date(2026, 3, 1)
        missed = date(2026, 3, 2)
        today = date(2026, 3, 3)
        hydration.log_water(2000, now=at(restored, 12))

        self.assertEqual(hydration.goal_streak(today), 0)
        self.assertTrue(hydration.can_use_freeze(today))

        self.assertTrue(hydration.use_streak_freeze(today))
        self.assertEqual(hydration.goal_streak(today), 2)
        self.assertTrue(hydration.progress(day=today)["streak"] >= 2)

        # One per week: a second grace day is refused.
        self.assertFalse(hydration.can_use_freeze(today))
        self.assertFalse(hydration.use_streak_freeze(today))

    def test_no_grace_day_when_yesterday_was_met(self):
        from services import hydration_service as hydration

        day = date(2026, 3, 5)
        hydration.log_water(2000, now=at(day - timedelta(days=1), 12))
        self.assertFalse(hydration.can_use_freeze(day))
        self.assertFalse(hydration.use_streak_freeze(day))


if __name__ == "__main__":
    unittest.main()
