"""
Unit Tests for Local Multiuser Authentication
"""

import sqlite3
import tempfile
import unittest
from pathlib import Path

import database.auth as auth


class TestAuth(unittest.TestCase):
    def setUp(self):
        self._tmp = Path(tempfile.mkdtemp(prefix="command-center-auth-"))
        self._originals = (auth.AUTH_DB_PATH, auth.USERS_DIR)
        auth.AUTH_DB_PATH = self._tmp / "auth.db"
        auth.USERS_DIR = self._tmp / "users"
        auth.init_auth_db()

    def tearDown(self):
        auth.AUTH_DB_PATH, auth.USERS_DIR = self._originals

    def test_create_and_verify_account(self):
        created = auth.create_user("Ammar", "secret123", "Ammar K.")
        self.assertEqual(created["username"], "Ammar")
        self.assertEqual(created["display_name"], "Ammar K.")

        account = auth.verify_user("Ammar", "secret123")
        self.assertIsNotNone(account)
        self.assertEqual(account["username"], "Ammar")
        self.assertIsNone(auth.verify_user("Ammar", "wrong-password"))

    def test_duplicate_username_is_rejected_case_insensitively(self):
        auth.create_user("ammar", "secret123")
        with self.assertRaises(ValueError):
            auth.create_user("AMMAR", "another123")

    def test_short_password_and_bad_username_are_rejected(self):
        with self.assertRaises(ValueError):
            auth.create_user("validname", "abc")
        with self.assertRaises(ValueError):
            auth.create_user("!", "secret123")

    def test_password_is_not_stored_in_plain_text(self):
        auth.create_user("hashcheck", "plaintext-pass")
        with sqlite3.connect(str(auth.AUTH_DB_PATH)) as conn:
            stored = conn.execute(
                "SELECT salt, password_hash FROM users WHERE username = 'hashcheck'"
            ).fetchone()
        self.assertNotEqual(stored[1], "plaintext-pass")
        self.assertEqual(len(stored[0]), 32)
        self.assertEqual(len(stored[1]), 64)

    def test_change_password_requires_the_current_one(self):
        auth.create_user("changer", "oldpass1")
        with self.assertRaises(ValueError):
            auth.change_password("changer", "nope", "newpass1")
        auth.change_password("changer", "oldpass1", "newpass1")
        self.assertIsNone(auth.verify_user("changer", "oldpass1"))
        self.assertIsNotNone(auth.verify_user("changer", "newpass1"))

    def test_session_token_roundtrip_and_sign_out(self):
        auth.create_user("tester", "secret123")
        token = auth.create_session("tester")

        account = auth.resolve_session(token)
        self.assertEqual(account["username"], "tester")

        auth.delete_session(token)
        self.assertIsNone(auth.resolve_session(token))
        self.assertIsNone(auth.resolve_session("not-a-real-token"))

    def test_expired_sessions_are_pruned_on_new_login(self):
        auth.create_user("pruner", "secret123")
        with sqlite3.connect(str(auth.AUTH_DB_PATH)) as conn:
            conn.execute(
                "INSERT INTO sessions (token, username, created_at, expires_at) VALUES (?, ?, ?, ?)",
                ("stale-token", "pruner", "2020-01-01T00:00:00", "2020-01-02T00:00:00"),
            )

        auth.create_session("pruner")
        with sqlite3.connect(str(auth.AUTH_DB_PATH)) as conn:
            remaining = [row[0] for row in conn.execute("SELECT token FROM sessions").fetchall()]

        self.assertNotIn("stale-token", remaining)
        self.assertEqual(len(remaining), 1)

    def test_each_account_gets_a_private_database_path(self):
        first = auth.user_db_path("one")
        second = auth.user_db_path("two")
        self.assertNotEqual(first, second)
        self.assertEqual(first.parent, auth.USERS_DIR)

    def test_first_account_adopts_existing_data_once(self):
        legacy = self._tmp / "legacy.db"
        with sqlite3.connect(str(legacy)) as conn:
            conn.execute("CREATE TABLE tasks (id INTEGER PRIMARY KEY, title TEXT)")
            conn.execute("INSERT INTO tasks (title) VALUES ('existing work')")

        original = auth.DB_PATH
        auth.DB_PATH = legacy
        try:
            self.assertTrue(auth.adopt_legacy_data("adopter"))
            with sqlite3.connect(str(auth.user_db_path("adopter"))) as conn:
                rows = conn.execute("SELECT title FROM tasks").fetchall()
            self.assertEqual(rows, [("existing work",)])

            # Only ever runs once: not again for the same user, not for a second one
            self.assertFalse(auth.adopt_legacy_data("adopter"))
            self.assertFalse(auth.adopt_legacy_data("someone-else"))
        finally:
            auth.DB_PATH = original

    def test_count_users_tracks_registrations(self):
        self.assertEqual(auth.count_users(), 0)
        auth.create_user("first", "secret123")
        self.assertEqual(auth.count_users(), 1)
        self.assertEqual([u["username"] for u in auth.list_users()], ["first"])


if __name__ == "__main__":
    unittest.main()
