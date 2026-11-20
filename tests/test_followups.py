"""
Tests for the follow-up features: task archiving, spaced repetition, the weekly
review, the cash-flow forecast, CSV import, cross-module search and diagnostics.

Each test gets its own throwaway database so real accounts are never touched.
"""

import os
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

import database.auth as auth
from database.connection import db_session, set_active_db
from database.migrations import LATEST_VERSION, current_version
from database.schema import init_db


class TempDatabaseTest(unittest.TestCase):
    def setUp(self):
        self._tmp = Path(tempfile.mkdtemp(prefix="orbnest-followup-"))
        self._originals = (auth.AUTH_DB_PATH, auth.USERS_DIR)
        auth.AUTH_DB_PATH = self._tmp / "auth.db"
        auth.USERS_DIR = self._tmp / "users"
        self.db_path = self._tmp / "account.db"
        set_active_db(self.db_path)
        init_db()

    def tearDown(self):
        auth.AUTH_DB_PATH, auth.USERS_DIR = self._originals


class TestMigrationVersion(TempDatabaseTest):
    def test_latest_version_includes_this_batch(self):
        import sqlite3

        conn = sqlite3.connect(str(self.db_path))
        try:
            self.assertEqual(current_version(conn), LATEST_VERSION)
            self.assertGreaterEqual(LATEST_VERSION, 3)
            columns = [row[1] for row in conn.execute("PRAGMA table_info(document_flashcards)")]
            for column in ("ease", "interval_days", "repetitions", "due_date", "last_reviewed"):
                self.assertIn(column, columns)
            task_columns = [row[1] for row in conn.execute("PRAGMA table_info(tasks)")]
            self.assertIn("archived_at", task_columns)
        finally:
            conn.close()


class TestTaskArchive(TempDatabaseTest):
    def test_archiving_hides_tasks_but_keeps_them(self):
        from services.task_service import (
            archive_completed_tasks,
            archive_task,
            count_archived_tasks,
            create_task,
            get_all_tasks,
            get_task_metrics,
            mark_task_status,
            restore_task,
        )

        done = create_task("Ship the release", "Medium", date.today().isoformat())
        open_task = create_task("Write the notes", "Low", date.today().isoformat())
        mark_task_status(done, "Completed")

        self.assertEqual(archive_completed_tasks(), 1)
        visible = [t["id"] for t in get_all_tasks()]
        self.assertIn(open_task, visible)
        self.assertNotIn(done, visible)
        self.assertIn(done, [t["id"] for t in get_all_tasks(include_archived=True)])
        self.assertEqual(count_archived_tasks(), 1)
        self.assertEqual(get_task_metrics()["completed"], 0)  # archived work leaves the metrics

        self.assertTrue(restore_task(done))
        self.assertEqual(count_archived_tasks(), 0)
        self.assertTrue(archive_task(open_task))


class TestSpacedRepetition(TempDatabaseTest):
    def _make_card(self) -> int:
        now = date.today().isoformat()
        with db_session() as conn:
            cursor = conn.execute(
                "INSERT INTO documents (filename, file_type, file_size, content_text, page_count, uploaded_at)"
                " VALUES ('biology.pdf', 'pdf', 10, 'Cells are the unit of life.', 1, ?)",
                (now,),
            )
            doc_id = cursor.lastrowid
            card = conn.execute(
                "INSERT INTO document_flashcards (document_id, front, back, page_number, created_at)"
                " VALUES (?, 'What is a cell?', 'The unit of life.', 1, ?)",
                (doc_id, now),
            )
            return int(card.lastrowid)

    def test_cards_are_due_then_rescheduled(self):
        from services.review_service import card_stats, due_cards, due_count, grade_card

        card_id = self._make_card()
        self.assertEqual(due_count(), 1)
        self.assertEqual(len(due_cards()), 1)

        first = grade_card(card_id, 4)
        self.assertEqual(first["repetitions"], 1)
        self.assertEqual(first["interval_days"], 1)
        self.assertEqual(first["due_date"], (date.today() + timedelta(days=1)).isoformat())
        self.assertEqual(due_count(), 0)

        second = grade_card(card_id, 4)
        self.assertEqual(second["interval_days"], 6)

        forgotten = grade_card(card_id, 0)
        self.assertEqual(forgotten["repetitions"], 0)
        self.assertEqual(forgotten["interval_days"], 1)
        self.assertEqual(card_stats()["due"], 0)

    def test_grade_unknown_card_returns_none(self):
        from services.review_service import grade_card

        self.assertIsNone(grade_card(9999, 5))


class TestWeeklyReview(TempDatabaseTest):
    def test_review_counts_the_last_seven_days(self):
        from services.expense_service import add_transaction
        from services.habit_service import create_habit, log_habit_progress
        from services.review_service import build_weekly_review, weekly_review_markdown
        from services.task_service import create_task, mark_task_status

        task_id = create_task("Finish report", "High", date.today().isoformat())
        mark_task_status(task_id, "Completed")
        add_transaction("Income", "Salary", 5000, date.today().isoformat(), "Pay")
        add_transaction("Expense", "Food & Dining", 400, date.today().isoformat(), "Groceries")
        habit_id = create_habit("Stretch", "", "Daily", 1)
        log_habit_progress(habit_id, date.today().isoformat(), 1)

        review = build_weekly_review()
        self.assertEqual(review["tasks_done"], 1)
        self.assertEqual(review["income"], 5000)
        self.assertEqual(review["expense"], 400)
        self.assertEqual(review["net"], 4600)
        self.assertGreaterEqual(review["habit_checks"], 1)
        self.assertIn("Food & Dining", review["top_categories"][0]["category"])

        markdown = weekly_review_markdown(review, "PKR")
        self.assertIn("Weekly review", markdown)
        self.assertIn("Rs.", markdown)


class TestForecast(TempDatabaseTest):
    def test_recurring_expense_is_projected_once(self):
        from services.forecast_service import build_forecast
        from services.recurring_service import create_rule

        today = date.today()
        create_rule(
            kind="expense",
            title="Rent",
            frequency="Monthly",
            start_date=today.isoformat(),
            category="Housing",
            amount=25000,
            day_of_month=today.day,
        )

        forecast = build_forecast(60, today=today)
        # The occurrence due today has already been written by the app, so only
        # later ones are projected.
        self.assertEqual(forecast["scheduled_expense"], 25000)
        self.assertEqual(len(forecast["events"]), 1)
        self.assertGreater(forecast["events"][0]["date"], today.isoformat())


class TestCsvImport(TempDatabaseTest):
    TXN_CSV = (
        "date,type,category,amount,description\n"
        "2026-01-05,Expense,Food & Dining,1250.50,Groceries\n"
        "05/01/2026,Income,Salary,\"5,000\",January pay\n"
        "not-a-date,Expense,Other,10,Broken row\n"
    )

    def test_transactions_are_validated_then_imported(self):
        from services.expense_service import get_financial_summary
        from services.import_service import import_transactions_csv, parse_transactions_csv

        preview = parse_transactions_csv(self.TXN_CSV)
        self.assertEqual(len(preview["rows"]), 2)
        self.assertEqual(len(preview["errors"]), 1)
        self.assertEqual(preview["rows"][1]["type"], "Income")
        self.assertEqual(preview["rows"][1]["amount"], 5000.0)

        result = import_transactions_csv(self.TXN_CSV)
        self.assertEqual(result["imported"], 2)
        self.assertEqual(get_financial_summary("2026-01")["monthly_income"], 5000.0)

    def test_missing_columns_are_reported(self):
        from services.import_service import parse_transactions_csv

        result = parse_transactions_csv("foo,bar\n1,2\n")
        self.assertEqual(result["rows"], [])
        self.assertTrue(result["errors"])

    def test_tasks_are_imported(self):
        from services.import_service import import_tasks_csv
        from services.task_service import get_all_tasks

        csv_text = "title,priority,due_date\nCall the bank,High,2026-02-01\n"
        result = import_tasks_csv(csv_text)
        self.assertEqual(result["imported"], 1)
        titles = [t["title"] for t in get_all_tasks()]
        self.assertIn("Call the bank", titles)


class TestSearch(TempDatabaseTest):
    def test_search_spans_modules(self):
        from services.expense_service import add_transaction
        from services.notes_service import create_note
        from services.search_service import search_everything
        from services.task_service import create_task

        create_task("Alpha launch checklist", "High", date.today().isoformat())
        create_note("Alpha notes", "Alpha planning details")
        add_transaction("Expense", "Other", 50, date.today().isoformat(), "Alpha subscription")

        results = search_everything("alpha")
        modules = {r["module"] for r in results}
        self.assertIn("Tasks", modules)
        self.assertIn("Notes", modules)
        self.assertIn("Finance", modules)
        self.assertEqual(search_everything("a"), [])  # too short to be useful

    def test_documents_are_found_through_the_chunk_index(self):
        from services.document_service import search_document_chunks
        from services.search_service import search_everything

        with db_session() as conn:
            cursor = conn.execute(
                "INSERT INTO documents (filename, file_type, file_size, content_text, page_count, uploaded_at)"
                " VALUES ('photosynthesis.pdf', 'pdf', 12, 'Plants convert light.', 1, ?)",
                (date.today().isoformat(),),
            )
            doc_id = cursor.lastrowid
            conn.execute(
                "INSERT INTO document_chunks (document_id, chunk_index, chunk_text)"
                " VALUES (?, 0, 'Chlorophyll absorbs sunlight during photosynthesis.')",
                (doc_id,),
            )

        chunks = search_document_chunks("photosynthesis")
        self.assertTrue(chunks)
        self.assertEqual(chunks[0]["filename"], "photosynthesis.pdf")
        self.assertIn("Documents", {r["module"] for r in search_everything("photosynthesis")})


class TestDiagnostics(TempDatabaseTest):
    def setUp(self):
        super().setUp()
        self._old_log_dir = os.environ.get("COMMAND_CENTER_LOG_DIR")
        os.environ["COMMAND_CENTER_LOG_DIR"] = str(self._tmp / "logs")

    def tearDown(self):
        if self._old_log_dir is None:
            os.environ.pop("COMMAND_CENTER_LOG_DIR", None)
        else:
            os.environ["COMMAND_CENTER_LOG_DIR"] = self._old_log_dir
        super().tearDown()

    def test_events_are_logged_and_snapshotted(self):
        from services.diagnostics import (
            error_count_today,
            health_snapshot,
            log_event,
            log_exception,
            recent_events,
        )

        log_exception("dashboard", ValueError("boom"))
        log_event("INFO", "started")

        events = recent_events(5)
        self.assertTrue(any("boom" in line for line in events))
        self.assertEqual(error_count_today(), 1)

        snapshot = health_snapshot()
        self.assertEqual(snapshot["schema_version"], LATEST_VERSION)
        self.assertIsNotNone(snapshot["db_name"])


if __name__ == "__main__":
    unittest.main()
