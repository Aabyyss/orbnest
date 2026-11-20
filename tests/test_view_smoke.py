"""
Smoke tests: every workspace must render for a seeded account.

The suite had 104 passing unit tests while the dashboard was crashing on every
empty database, and while two different cached aggregates returned the same
dict. Rendering each view once closes that gap cheaply.
"""

import shutil
import tempfile
import unittest
from datetime import date
from pathlib import Path

import database.auth as auth
from database.connection import active_db_path, db_session, set_active_db
from database.schema import init_db
from streamlit.testing.v1 import AppTest

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")

VIEWS = [
    "⚡ Executive Dashboard",
    "📅 Today",
    "🤖 AI Nova",
    "📝 iPad Notes",
    "⏱️ Study & Focus Partner",
    "📋 Task Management",
    "💰 Financial Intelligence",
    "🎯 Habit & Streaks",
    "📄 Document Intelligence",
]


class TestEveryViewRenders(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = Path(tempfile.mkdtemp(prefix="orbnest-smoke-"))
        cls._previous_active_db = active_db_path()
        cls._originals = (auth.AUTH_DB_PATH, auth.USERS_DIR, auth.DB_PATH)
        auth.AUTH_DB_PATH = cls._tmp / "auth.db"
        auth.USERS_DIR = cls._tmp / "users"
        auth.DB_PATH = cls._tmp / "no-legacy.db"
        auth.init_auth_db()
        auth.create_user("smoke", "smoke-pass-1", "Smoke Tester")
        cls.token = auth.create_session("smoke")

        set_active_db(auth.user_db_path("smoke"))
        init_db()
        cls._seed()

    @classmethod
    def tearDownClass(cls):
        auth.AUTH_DB_PATH, auth.USERS_DIR, auth.DB_PATH = cls._originals
        # Point services back at a real database before deleting the temp one,
        # otherwise whichever test runs next writes into a removed directory.
        set_active_db(cls._previous_active_db)
        shutil.rmtree(cls._tmp, ignore_errors=True)

    @staticmethod
    def _seed():
        from services.expense_service import add_transaction, set_category_budget
        from services.habit_service import create_habit, log_habit_progress
        from services.notes_service import create_note
        from services.study_service import log_study_session
        from services.task_service import create_task, mark_task_status

        today = date.today().isoformat()
        task_id = create_task("Smoke test task", "High", today, "Rendered by the test suite")
        create_task("Overdue task", "Urgent", "2020-01-01")
        mark_task_status(task_id, "Completed")
        add_transaction("Income", "Salary", 4200, today, "Test salary")
        add_transaction("Expense", "Food & Dining", 300, today, "Test groceries")
        set_category_budget("Food & Dining", 1000)
        habit_id = create_habit("Smoke habit", "One check a day", "Daily", 1)
        log_habit_progress(habit_id, today, 1)
        create_note("Smoke note", "A note used by the smoke test.")
        log_study_session("Smoke subject", 25, "Pomodoro", "Rabbit", "Test session")

        with db_session() as conn:
            cursor = conn.execute(
                "INSERT INTO documents (filename, file_type, file_size, content_text, page_count, uploaded_at)"
                " VALUES ('smoke.txt', 'txt', 40, 'Photosynthesis converts light into energy.', 1, ?)",
                (today,),
            )
            doc_id = cursor.lastrowid
            conn.execute(
                "INSERT INTO document_chunks (document_id, chunk_index, chunk_text)"
                " VALUES (?, 0, 'Photosynthesis converts light into chemical energy.')",
                (doc_id,),
            )
            conn.execute(
                "INSERT INTO document_flashcards (document_id, front, back, page_number, created_at)"
                " VALUES (?, 'What does photosynthesis do?', 'Converts light into energy.', 1, ?)",
                (doc_id, today),
            )

    def _run_view(self, view: str) -> AppTest:
        app = AppTest.from_file(APP_PATH, default_timeout=180)
        app.query_params["s"] = self.token
        app.session_state["selected_view"] = view
        app.run()
        return app

    def test_views_render_without_exceptions(self):
        for view in VIEWS:
            with self.subTest(view=view):
                app = self._run_view(view)
                messages = [str(e.value) for e in app.exception]
                self.assertEqual(messages, [], f"{view} raised: {messages}")

    def test_sidebar_search_finds_seeded_content(self):
        app = self._run_view("📅 Today")
        app.text_input(key="global_search_input").set_value("smoke").run()
        self.assertEqual([str(e.value) for e in app.exception], [])
        labels = [b.label for b in app.button]
        self.assertTrue(any(label.startswith("Open ") for label in labels), labels)


if __name__ == "__main__":
    unittest.main()
