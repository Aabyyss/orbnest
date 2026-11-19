"""
Unit Tests for Study Time Tracker & Digital Partner Service
"""

import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path

import database.connection as _connection

# Every test runs against a throwaway database, never the user's real one
_TEST_ROOT = Path(tempfile.mkdtemp(prefix="command-center-tests-"))
_connection.set_active_db(_TEST_ROOT / "test.db")

from database.connection import db_session
from database.schema import init_db
from config.settings import DEFAULT_STUDY_DAILY_GOAL, STUDY_MAX_CUSTOM_PRESETS
from services.study_service import (
    log_study_session,
    get_study_sessions,
    delete_study_session,
    get_study_metrics,
    get_daily_goal_minutes,
    set_daily_goal_minutes,
    get_saved_partner,
    save_partner,
    get_saved_partner_name,
    save_partner_name,
    get_chime_enabled,
    set_chime_enabled,
    get_custom_presets,
    save_custom_preset,
    delete_custom_preset,
    get_bond,
    get_hourly_focus,
    get_best_focus_hour,
    get_neglected_subjects,
    start_tracked_session,
    get_active_session,
    clear_active_session,
    finish_tracked_session,
    extend_tracked_session,
    get_goal_history,
    set_study_target,
    delete_study_target,
    get_study_targets,
    get_pace_summary,
    get_pace_briefing,
    get_goal_pace_gap,
    get_pace_streak,
    format_minutes_short,
    attach_document,
    get_session_document_map,
    get_document_review_prompt,
    export_sessions_csv,
    normalize_partner_name,
    get_partner_profile,
    PARTNER_PROFILES,
)


class TestStudyService(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()

    def setUp(self):
        # Clear study sessions and preferences for isolated test runs
        with db_session() as conn:
            conn.execute("DELETE FROM study_session_documents")
            conn.execute("DELETE FROM study_sessions")
            conn.execute("DELETE FROM study_settings")
            conn.execute("DELETE FROM study_goal_history")
            conn.execute("DELETE FROM study_targets")
        # Every test starts from the default daily focus goal
        set_daily_goal_minutes(DEFAULT_STUDY_DAILY_GOAL)

    def _seed_goal(self, day_iso: str, minutes: int) -> None:
        """Records that the daily goal was `minutes` from `day_iso` onwards."""
        with db_session() as conn:
            conn.execute(
                "INSERT INTO study_goal_history (effective_date, goal_minutes, updated_at) VALUES (?, ?, ?) "
                "ON CONFLICT(effective_date) DO UPDATE SET goal_minutes = excluded.goal_minutes",
                (day_iso, minutes, datetime.now().isoformat()),
            )

    def test_normalize_partner_name(self):
        self.assertEqual(normalize_partner_name("Rabbit 🐰"), "Rabbit")
        self.assertEqual(normalize_partner_name("Fox 🦊"), "Fox")
        self.assertEqual(normalize_partner_name("Koala 🐨"), "Koala")
        self.assertEqual(normalize_partner_name("AI Robot 🤖"), "AI Robot")
        self.assertEqual(normalize_partner_name("unknown"), "Rabbit")

    def test_get_partner_profile(self):
        profile = get_partner_profile("Fox")
        self.assertEqual(profile["species"], "Fox")
        self.assertIn("quotes", profile)
        self.assertGreater(len(profile["quotes"]), 0)

    def test_partner_custom_naming_and_default_nova(self):
        # Default companion name must be Nova
        with db_session() as conn:
            conn.execute("DELETE FROM study_settings WHERE key = 'partner_custom_name'")
        self.assertEqual(get_saved_partner_name(), "Nova")

        # Custom naming can be saved and retrieved
        save_partner_name("Starla")
        self.assertEqual(get_saved_partner_name(), "Starla")

        # Profile reflects custom name
        fox_prof = get_partner_profile("Fox")
        self.assertEqual(fox_prof["name"], "Starla")

        # Explicit override
        rabbit_prof = get_partner_profile("Rabbit", custom_name="Mochi")
        self.assertEqual(rabbit_prof["name"], "Mochi")

    def test_log_and_get_study_sessions(self):
        s_id1 = log_study_session(
            subject="Algorithms",
            duration_minutes=25,
            session_type="Pomodoro",
            partner_type="Rabbit",
            notes="Dynamic programming review",
        )
        self.assertIsInstance(s_id1, int)

        s_id2 = log_study_session(
            subject="System Design",
            duration_minutes=50,
            session_type="Deep Work",
            partner_type="Fox",
        )
        self.assertIsInstance(s_id2, int)

        sessions = get_study_sessions()
        self.assertEqual(len(sessions), 2)
        # Newest first
        self.assertEqual(sessions[0]["subject"], "System Design")
        self.assertEqual(sessions[0]["partner_type"], "Fox")
        self.assertEqual(sessions[1]["subject"], "Algorithms")

    def test_filter_study_sessions_by_subject(self):
        log_study_session("Math", 30)
        log_study_session("History", 45)
        log_study_session("Math", 20)

        math_sessions = get_study_sessions(subject="Math")
        self.assertEqual(len(math_sessions), 2)
        history_sessions = get_study_sessions(subject="History")
        self.assertEqual(len(history_sessions), 1)

    def test_delete_study_session(self):
        s_id = log_study_session("Physics", 40)
        self.assertTrue(delete_study_session(s_id))
        self.assertEqual(len(get_study_sessions()), 0)
        self.assertFalse(delete_study_session(99999))

    def test_get_study_metrics(self):
        today = date.today()
        yesterday = today - timedelta(days=1)

        log_study_session("Machine Learning", 60, date_str=today.isoformat())
        log_study_session("Machine Learning", 30, date_str=today.isoformat())
        log_study_session("Philosophy", 30, date_str=yesterday.isoformat())

        # The 30 minute target has been in force since yesterday, so both days
        # clear the goal that was active on them
        self._seed_goal(yesterday.isoformat(), 30)
        set_daily_goal_minutes(30)
        metrics = get_study_metrics()
        self.assertEqual(metrics["total_sessions"], 3)
        self.assertEqual(metrics["total_minutes"], 120)
        self.assertEqual(metrics["total_hours"], 2.0)
        self.assertEqual(metrics["today_sessions"], 2)
        self.assertEqual(metrics["today_minutes"], 90)
        self.assertEqual(metrics["top_subject"], "Machine Learning")
        self.assertEqual(metrics["current_streak"], 2)
        self.assertEqual(metrics["daily_goal_minutes"], 30)
        self.assertTrue(metrics["today_goal_met"])
        self.assertEqual(metrics["minutes_to_goal"], 0)
        self.assertIn("Machine Learning", metrics["subject_breakdown"])
        self.assertEqual(metrics["subject_breakdown"]["Machine Learning"], 90)

    def test_daily_goal_is_persisted_and_clamped(self):
        self.assertEqual(set_daily_goal_minutes(90), 90)
        self.assertEqual(get_daily_goal_minutes(), 90)

        self.assertEqual(set_daily_goal_minutes(0), 1)
        self.assertEqual(get_daily_goal_minutes(), 1)

        self.assertEqual(set_daily_goal_minutes(5000), 1440)
        self.assertEqual(get_daily_goal_minutes(), 1440)

    def test_break_sessions_never_count_as_focus(self):
        today = date.today().isoformat()
        log_study_session("Algorithms", 30, "Pomodoro", date_str=today)
        log_study_session("Algorithms", 25, "Short Break", date_str=today)
        log_study_session("Algorithms", 15, "Long Break", date_str=today)

        metrics = get_study_metrics()
        self.assertEqual(metrics["total_minutes"], 30)
        self.assertEqual(metrics["total_sessions"], 1)
        self.assertEqual(metrics["today_minutes"], 30)
        self.assertEqual(metrics["break_minutes"], 40)
        self.assertEqual(metrics["today_break_minutes"], 40)
        self.assertEqual(metrics["subject_breakdown"], {"Algorithms": 30})
        # 30 focus minutes plus 40 break minutes must not satisfy a 60 minute goal
        self.assertFalse(metrics["today_goal_met"])
        self.assertEqual(metrics["current_streak"], 0)
        self.assertEqual(metrics["minutes_to_goal"], 30)

    def test_streak_requires_meeting_the_daily_goal(self):
        today = date.today()
        # 60 was the goal two days ago, then it was lowered to 30 for yesterday
        self._seed_goal((today - timedelta(days=2)).isoformat(), 60)
        self._seed_goal((today - timedelta(days=1)).isoformat(), 30)

        log_study_session("Physics", 90, date_str=today.isoformat())
        log_study_session("Physics", 30, date_str=(today - timedelta(days=1)).isoformat())
        log_study_session("Physics", 90, date_str=(today - timedelta(days=2)).isoformat())

        # Each day meets the goal it was studied under: 90>=60, 30>=30, 90>=60
        set_daily_goal_minutes(60)
        self.assertEqual(get_study_metrics()["current_streak"], 3)

        # Raising today's goal cannot retroactively penalise the earlier days,
        # but today itself (90) now falls short of 120, so the streak is the
        # two completed days before it
        set_daily_goal_minutes(120)
        self.assertEqual(get_daily_goal_minutes((today - timedelta(days=1)).isoformat()), 30)
        self.assertEqual(get_study_metrics()["current_streak"], 2)

    def test_companion_and_chime_preferences_persist(self):
        self.assertEqual(get_saved_partner(), "Rabbit")

        save_partner("Fox 🦊")
        self.assertEqual(get_saved_partner(), "Fox")

        self.assertTrue(get_chime_enabled())
        set_chime_enabled(False)
        self.assertFalse(get_chime_enabled())
        set_chime_enabled(True)
        self.assertTrue(get_chime_enabled())

    def test_custom_presets_are_capped_and_removable(self):
        save_custom_preset("Thesis Sprint", 40)
        presets = get_custom_presets()
        self.assertEqual(len(presets), 1)
        self.assertEqual(presets[0]["label"], "Thesis Sprint")
        self.assertEqual(presets[0]["minutes"], 40)

        save_custom_preset("A", 20)
        save_custom_preset("B", 30)
        save_custom_preset("C", 35)
        presets = get_custom_presets()
        self.assertEqual(len(presets), STUDY_MAX_CUSTOM_PRESETS)
        self.assertEqual([p["label"] for p in presets], ["A", "B", "C"])

        delete_custom_preset("B")
        self.assertEqual([p["label"] for p in get_custom_presets()], ["A", "C"])

    def test_bond_level_tracks_focus_minutes(self):
        log_study_session("Algorithms", 90, "Pomodoro", partner_type="Rabbit")
        log_study_session("Algorithms", 25, "Short Break", partner_type="Rabbit")

        bond = get_bond("Rabbit")
        self.assertEqual(bond["minutes"], 90)  # breaks never build bond
        self.assertEqual(bond["level"], 2)
        self.assertEqual(bond["minutes_into_level"], 30)
        self.assertEqual(bond["minutes_to_next"], 30)
        self.assertEqual(get_bond("Fox")["level"], 1)

    def test_deadline_target_upsert_and_delete(self):
        today = date.today()
        deadline = (today + timedelta(days=30)).isoformat()

        set_study_target("Thesis Writing", deadline, 12.5)
        targets = get_study_targets()
        self.assertEqual(len(targets), 1)
        self.assertEqual(targets[0]["subject"], "Thesis Writing")
        self.assertEqual(targets[0]["estimated_minutes"], 750)
        self.assertEqual(targets[0]["days_left"], 30)

        # Same subject again updates in place rather than duplicating
        set_study_target("Thesis Writing", deadline, 20)
        targets = get_study_targets()
        self.assertEqual(len(targets), 1)
        self.assertEqual(targets[0]["estimated_minutes"], 1200)

        with self.assertRaises(ValueError):
            set_study_target("", deadline, 5)
        with self.assertRaises(ValueError):
            set_study_target("Physics", deadline, 0)
        with self.assertRaises(ValueError):
            set_study_target("Physics", "not-a-date", 5)

        self.assertTrue(delete_study_target("Thesis Writing"))
        self.assertEqual(get_study_targets(), [])
        self.assertFalse(delete_study_target("Thesis Writing"))

    def test_deadline_pace_required_per_day(self):
        today = date.today()
        set_study_target("Organic Chemistry", (today + timedelta(days=9)).isoformat(), 9)
        # Pretend the target was set six days ago, so the window is 6 days in
        with db_session() as conn:
            conn.execute(
                "UPDATE study_targets SET created_at = ? WHERE subject = ?",
                ((today - timedelta(days=6)).isoformat() + "T00:00:00", "Organic Chemistry"),
            )
        log_study_session("Organic Chemistry", 120, date_str=today.isoformat())

        target = get_study_targets()[0]
        self.assertEqual(target["studied_minutes"], 120)
        self.assertEqual(target["estimated_minutes"], 540)
        self.assertEqual(target["remaining_minutes"], 420)
        self.assertEqual(target["days_left"], 9)
        # 6 of 15 window days elapsed -> 216 minutes should be done by now
        self.assertEqual(target["expected_minutes"], 216)
        self.assertFalse(target["on_pace"])
        self.assertEqual(target["behind_minutes"], 96)
        # 420 minutes across the 9 remaining days plus today
        self.assertEqual(target["days_to_work"], 10)
        self.assertEqual(target["required_per_day"], 42)
        self.assertAlmostEqual(target["progress"], 0.2222, places=4)

    def test_deadline_pace_when_ahead_or_overdue(self):
        today = date.today()

        # Fully logged estimate: nothing left to schedule
        set_study_target("Linear Algebra", (today + timedelta(days=5)).isoformat(), 2)
        log_study_session("Linear Algebra", 120, date_str=today.isoformat())
        done = [t for t in get_study_targets() if t["subject"] == "Linear Algebra"][0]
        self.assertEqual(done["remaining_minutes"], 0)
        self.assertEqual(done["required_per_day"], 0)
        self.assertTrue(done["on_pace"])
        self.assertEqual(done["progress"], 1.0)

        # A passed deadline with work left is flagged overdue
        set_study_target("Physics", (today - timedelta(days=2)).isoformat(), 3)
        log_study_session("Physics", 30, date_str=today.isoformat())
        late = [t for t in get_study_targets() if t["subject"] == "Physics"][0]
        self.assertTrue(late["overdue"])
        self.assertEqual(late["days_left"], -2)
        self.assertEqual(late["remaining_minutes"], 150)
        self.assertEqual(late["required_per_day"], 150)

        summary = get_pace_summary()
        self.assertEqual(summary["subject_count"], 2)
        self.assertEqual(summary["total_remaining_minutes"], 150)
        self.assertEqual(summary["required_per_day"], 150)
        self.assertFalse(summary["on_pace"])
        self.assertEqual(summary["nearest_target_date"], (today - timedelta(days=2)).isoformat())
        self.assertEqual(summary["nearest_days_left"], -2)

    def test_format_minutes_short(self):
        self.assertEqual(format_minutes_short(0), "0m")
        self.assertEqual(format_minutes_short(45), "45m")
        self.assertEqual(format_minutes_short(60), "1h")
        self.assertEqual(format_minutes_short(96), "1h 36m")

    def _seed_uniform_rate(self, subject: str, minutes_per_day: int, days: int = 14, extra: int = 0):
        """Logs the same daily focus for the trailing window to set a known rate."""
        today = date.today()
        for offset in range(days):
            day = today - timedelta(days=offset)
            log_study_session(subject, minutes_per_day, date_str=day.isoformat())
        if extra:
            log_study_session(subject, extra, date_str=(today - timedelta(days=2)).isoformat())

    def test_feasibility_is_achievable_when_recent_rate_covers_the_average(self):
        today = date.today()
        self._seed_uniform_rate("Physics", 20)  # 280 minutes logged, 20/day
        set_study_target("Physics", (today + timedelta(days=10)).isoformat(), 5)  # 300m needed

        target = get_study_targets()[0]
        self.assertEqual(target["feasibility"], "achievable")
        self.assertEqual(target["recent_rate"], 20.0)
        # 20 minutes left at 20/day is finished today, ten days early
        self.assertEqual(target["forecast_finish"], today.isoformat())
        self.assertEqual(target["days_late"], -10)
        self.assertIn("already average", target["feasibility_note"])

    def test_feasibility_is_stretch_between_average_and_best_day(self):
        today = date.today()
        self._seed_uniform_rate("Orgo", 60, extra=80)  # 920/14 = 65.7/day, best day 140
        set_study_target("Orgo", (today + timedelta(days=6)).isoformat(), 30)  # 1800m needed

        target = get_study_targets()[0]
        self.assertEqual(target["best_day"], 140)
        self.assertAlmostEqual(target["recent_rate"], 65.71, places=2)
        self.assertGreater(target["required_per_day"], target["recent_rate"])
        self.assertLessEqual(target["required_per_day"], target["best_day"])
        self.assertEqual(target["feasibility"], "stretch")

    def test_feasibility_is_unlikely_when_never_done_before(self):
        today = date.today()
        self._seed_uniform_rate("Thesis Writing", 30)
        set_study_target("Thesis Writing", (today + timedelta(days=5)).isoformat(), 20)

        target = get_study_targets()[0]
        self.assertEqual(target["feasibility"], "unlikely")
        self.assertEqual(target["days_late"], 20)  # 780m left at 30/day, finished in 25 days, due in 5
        self.assertIn("never done", target["feasibility_note"])

    def test_forecast_needs_recent_sessions(self):
        set_study_target("Chemistry", (date.today() + timedelta(days=7)).isoformat(), 4)

        target = get_study_targets()[0]
        self.assertIsNone(target["forecast_finish"])
        self.assertIsNone(target["days_late"])
        self.assertEqual(target["feasibility"], "unlikely")
        self.assertIn("best day 0m", target["feasibility_note"])

    def test_pace_summary_counts_late_and_unlikely_targets(self):
        today = date.today()
        self._seed_uniform_rate("Thesis Writing", 20)
        set_study_target("Thesis Writing", (today + timedelta(days=4)).isoformat(), 20)
        set_study_target("Easy Subject", (today + timedelta(days=60)).isoformat(), 1)
        log_study_session("Easy Subject", 60, date_str=today.isoformat())

        summary = get_pace_summary()
        self.assertEqual(summary["subject_count"], 2)
        self.assertEqual(summary["late_subject_count"], 1)
        self.assertGreater(summary["worst_days_late"], 0)
        self.assertEqual(summary["unlikely_subject_count"], 1)

    def test_goal_pace_gap_flags_a_goal_below_the_requirement(self):
        set_daily_goal_minutes(30)
        today = date.today()
        set_study_target("Physics", (today + timedelta(days=5)).isoformat(), 5)  # 300m/6d = 50/day

        gap = get_goal_pace_gap()
        self.assertTrue(gap["has_targets"])
        self.assertEqual(gap["goal_minutes"], 30)
        self.assertEqual(gap["required_per_day"], 50)
        self.assertEqual(gap["gap_minutes"], 20)
        self.assertEqual(gap["suggested_goal"], 50)

        set_daily_goal_minutes(120)
        gap = get_goal_pace_gap()
        self.assertEqual(gap["gap_minutes"], -70)

    def test_goal_pace_gap_without_targets(self):
        set_daily_goal_minutes(45)
        gap = get_goal_pace_gap()
        self.assertFalse(gap["has_targets"])
        self.assertEqual(gap["gap_minutes"], -45)

    def test_pace_streak_counts_days_that_met_that_day_share(self):
        today = date.today()
        set_study_target("Mathematics & Logic", (today + timedelta(days=4)).isoformat(), 100 / 60)
        with db_session() as conn:
            conn.execute(
                "UPDATE study_targets SET created_at = ? WHERE subject = ?",
                ((today - timedelta(days=5)).isoformat() + "T00:00:00", "Mathematics & Logic"),
            )

        for offset in range(3):
            log_study_session(
                "Mathematics & Logic", 12, date_str=(today - timedelta(days=offset)).isoformat()
            )

        streak = get_pace_streak()
        self.assertTrue(streak["has_targets"])
        self.assertEqual(streak["required_today"], 10)
        self.assertTrue(streak["met_today"])
        self.assertGreaterEqual(streak["streak"], 3)

    def test_pace_streak_without_targets(self):
        streak = get_pace_streak()
        self.assertFalse(streak["has_targets"])
        self.assertEqual(streak["streak"], 0)

    def test_deadline_alert_appears_in_notifications(self):
        from services.notification_service import get_active_notifications

        today = date.today()
        set_study_target("Thesis Writing", (today + timedelta(days=3)).isoformat(), 10)
        with db_session() as conn:
            conn.execute(
                "UPDATE study_targets SET created_at = ? WHERE subject = ?",
                ((today - timedelta(days=4)).isoformat() + "T00:00:00", "Thesis Writing"),
            )

        titles = [n["title"] for n in get_active_notifications()]
        self.assertIn("Thesis Writing due in 3 day(s)", titles)

    def test_pace_briefing_reports_deadline_and_daily_average(self):
        self.assertFalse(get_pace_briefing()["has_targets"])

        today = date.today()
        set_study_target("Thesis Writing", (today + timedelta(days=9)).isoformat(), 9)
        with db_session() as conn:
            conn.execute(
                "UPDATE study_targets SET created_at = ? WHERE subject = ?",
                ((today - timedelta(days=6)).isoformat() + "T00:00:00", "Thesis Writing"),
            )
        log_study_session("Thesis Writing", 120, date_str=today.isoformat())

        brief = get_pace_briefing()
        self.assertTrue(brief["has_targets"])
        self.assertEqual(brief["subject"], "Thesis Writing")
        self.assertEqual(brief["days_left"], 9)
        self.assertEqual(brief["timing"], "9 day(s) left")
        self.assertEqual(brief["required_per_day"], 42)
        self.assertEqual(brief["required_per_day_text"], "42m")
        self.assertFalse(brief["on_pace"])
        self.assertEqual(brief["behind_text"], "1h 36m")
        self.assertIn("behind", brief["status"])

    def test_pace_briefing_due_today_and_overdue(self):
        today = date.today()
        set_study_target("Physics", today.isoformat(), 2)
        log_study_session("Physics", 30, date_str=today.isoformat())
        brief = get_pace_briefing()
        self.assertEqual(brief["timing"], "due today")
        self.assertEqual(brief["required_per_day"], 90)

        set_study_target("Physics", (today - timedelta(days=3)).isoformat(), 2)
        brief = get_pace_briefing()
        self.assertEqual(brief["timing"], "deadline passed 3 day(s) ago")

    def test_daily_briefing_includes_deadline_pace(self):
        from services.notification_service import generate_daily_briefing

        self.assertNotIn("Deadline Pace", generate_daily_briefing())

        set_study_target("Thesis Writing", (date.today() + timedelta(days=5)).isoformat(), 10)
        text = generate_daily_briefing()
        self.assertIn("Deadline Pace", text)
        self.assertIn("Thesis Writing", text)
        self.assertIn("/day", text)

    def test_pace_summary_is_empty_without_targets(self):
        summary = get_pace_summary()
        self.assertEqual(summary["subject_count"], 0)
        self.assertEqual(summary["required_per_day"], 0)
        self.assertTrue(summary["on_pace"])
        self.assertIsNone(summary["nearest_target_date"])

    def test_goal_changes_are_recorded_per_date(self):
        today_iso = date.today().isoformat()

        set_daily_goal_minutes(45)
        self.assertEqual(
            get_goal_history()[-1], {"effective_date": today_iso, "goal_minutes": 45}
        )

        # A second change on the same day updates that day's row instead of piling up
        set_daily_goal_minutes(90)
        today_rows = [h for h in get_goal_history() if h["effective_date"] == today_iso]
        self.assertEqual(today_rows, [{"effective_date": today_iso, "goal_minutes": 90}])
        self.assertEqual(get_daily_goal_minutes(), 90)

    def test_goal_history_backfills_legacy_single_value(self):
        with db_session() as conn:
            conn.execute("DELETE FROM study_goal_history")
            conn.execute(
                "INSERT OR REPLACE INTO study_settings (key, value, updated_at) VALUES (?, ?, ?)",
                ("daily_goal_minutes", "75", datetime.now().isoformat()),
            )

        long_ago = (date.today() - timedelta(days=40)).isoformat()
        self.assertEqual(get_daily_goal_minutes(long_ago), 75)
        self.assertEqual(get_goal_history()[0]["effective_date"], "1970-01-01")

    def test_goal_change_does_not_rewrite_past_streak(self):
        today = date.today()
        # The 30-minute goal was set three days ago...
        self._seed_goal((today - timedelta(days=3)).isoformat(), 30)
        # ...and the last two days comfortably cleared it
        for offset in (2, 1):
            log_study_session("History", 45, date_str=(today - timedelta(days=offset)).isoformat())

        self.assertEqual(get_study_metrics()["current_streak"], 2)

        # Raising the goal today must leave those days scored against 30
        set_daily_goal_minutes(120)
        self.assertEqual(get_daily_goal_minutes(), 120)
        self.assertEqual(get_daily_goal_minutes((today - timedelta(days=1)).isoformat()), 30)
        self.assertEqual(get_study_metrics()["current_streak"], 2)

    def test_tracked_session_lifecycle(self):
        start_tracked_session("Linear Algebra", 45, "Deep Work", "Koala")
        active = get_active_session()
        self.assertIsNotNone(active)
        self.assertEqual(active["subject"], "Linear Algebra")
        self.assertEqual(active["planned_minutes"], 45)
        self.assertFalse(active["is_complete"])

        result = finish_tracked_session(completed=True)
        self.assertEqual(result["minutes"], 45)
        self.assertIsNone(get_active_session())

        sessions = get_study_sessions()
        self.assertEqual(len(sessions), 1)
        self.assertEqual(sessions[0]["partner_type"], "Koala")

        start_tracked_session("Discard me", 25)
        clear_active_session()
        self.assertIsNone(get_active_session())

    def test_open_ended_tracked_session(self):
        start_tracked_session("Open Focus", 0, "Deep Work", "Fox")
        active = get_active_session()
        self.assertEqual(active["planned_minutes"], 0)
        self.assertFalse(active["is_complete"])
        self.assertEqual(active["progress"], 0.0)
        self.assertEqual(active["remaining_seconds"], 0)

        result = finish_tracked_session(completed=True)
        self.assertEqual(result["minutes"], 1)
        self.assertIsNone(get_active_session())

    def test_break_session_can_be_tracked_and_stays_out_of_focus(self):
        start_tracked_session("Recharge", 5, "Short Break", "Koala")
        self.assertEqual(get_active_session()["session_type"], "Short Break")

        result = finish_tracked_session(completed=True)
        self.assertEqual(result["minutes"], 5)
        self.assertEqual(len(get_study_sessions()), 1)
        self.assertEqual(get_study_metrics()["today_minutes"], 0)

    def test_extend_tracked_session(self):
        start_tracked_session("Thesis Writing", 25, "Pomodoro", "Fox")

        extended = extend_tracked_session(5)
        self.assertEqual(extended["planned_minutes"], 30)
        self.assertEqual(extended["remaining_seconds"], 30 * 60)

        clear_active_session()
        self.assertIsNone(extend_tracked_session(5))

    def test_focus_rhythm_and_neglected_subjects(self):
        today = date.today()
        log_study_session("Old Topic", 40, date_str=(today - timedelta(days=15)).isoformat())
        log_study_session("Fresh Topic", 40, date_str=today.isoformat())

        neglected = get_neglected_subjects(days=10)
        self.assertEqual([n["subject"] for n in neglected], ["Old Topic"])
        self.assertEqual(neglected[0]["days_ago"], 15)

        hourly = get_hourly_focus()
        self.assertIn(datetime.now().hour, hourly)
        self.assertIsNotNone(get_best_focus_hour())

    def test_document_link_and_csv_export(self):
        with db_session() as conn:
            cursor = conn.execute(
                "INSERT INTO documents (filename, file_type, file_size, content_text, page_count, uploaded_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                ("notes.txt", ".txt", 12, "Some content", 1, datetime.now().isoformat()),
            )
            doc_id = cursor.lastrowid

        session_id = log_study_session("Reading", 30, notes="chapter 2")
        attach_document(session_id, doc_id)
        log_study_session("Algorithms 25", 25, "Short Break")

        mapping = get_session_document_map()
        self.assertEqual(mapping[session_id], "notes.txt")

        prompt = get_document_review_prompt(doc_id)
        self.assertIn("notes.txt", prompt["question"])

        csv_text = export_sessions_csv()
        self.assertIn("counts_as_focus", csv_text)
        self.assertIn("notes.txt", csv_text)
        self.assertIn("no", csv_text)  # the break row is flagged

        with db_session() as conn:
            conn.execute("DELETE FROM documents")


if __name__ == "__main__":
    unittest.main()
