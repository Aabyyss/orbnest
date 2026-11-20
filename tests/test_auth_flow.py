"""
Sign-in screen flow tests.

Regression guard for a real bug: the screen used `st.tabs` whose order changed
between the first visit and later visits. Streamlit remembers the selected tab
by position, so submitting "Sign in" landed on the "Create account" tab (and
the reverse). The screen now switches with explicit buttons keyed by mode.
"""

import tempfile
import unittest
from pathlib import Path

import database.auth as auth
from database.connection import set_active_db
from database.schema import init_db
from streamlit.testing.v1 import AppTest

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")


class TestAuthGateFlow(unittest.TestCase):
    def setUp(self):
        self._tmp = Path(tempfile.mkdtemp(prefix="command-center-flow-"))
        self._original = (auth.AUTH_DB_PATH, auth.USERS_DIR, auth.DB_PATH)
        auth.AUTH_DB_PATH = self._tmp / "auth.db"
        auth.USERS_DIR = self._tmp / "users"
        auth.DB_PATH = self._tmp / "no-legacy.db"  # nothing to adopt in tests
        auth.init_auth_db()

        self.app = AppTest.from_file(APP_PATH, default_timeout=120)
        self.app.run()
        set_active_db(self._tmp / "unused.db")
        init_db()

    def tearDown(self):
        auth.AUTH_DB_PATH, auth.USERS_DIR, auth.DB_PATH = self._original

    # -- helpers ---------------------------------------------------------- #


    def _input_labels(self) -> list[str]:
        return [field.label for field in self.app.text_input]

    def _click_key(self, key: str) -> None:
        button = next(b for b in self.app.button if b.key == key)
        button.click().run()

    def _fill(self, key: str, value: str) -> None:
        field = next(f for f in self.app.text_input if f.key == key)
        field.set_value(value)

    def _submit(self, label: str) -> None:
        button = next(b for b in self.app.button if b.label == label)
        button.click().run()

    # -- tests ------------------------------------------------------------ #

    def test_first_run_shows_the_create_account_form(self):
        labels = [b.label for b in self.app.button]
        self.assertIn("Create account", labels)      # mode switch
        self.assertIn("Create account →", labels)    # submit button
        self.assertIn("Choose a username", self._input_labels())

    def test_switching_modes_shows_the_matching_form(self):
        self._click_key("auth_mode_signin")
        labels = self._input_labels()
        self.assertIn("Username", labels)
        self.assertNotIn("Choose a username", labels)

        self._click_key("auth_mode_signup")
        labels = self._input_labels()
        self.assertIn("Choose a username", labels)
        self.assertNotIn("Username", labels)

    def test_signing_in_does_not_jump_to_create_account(self):
        auth.create_user("flowuser", "flow-pass-1", "Flow User")
        # A fresh visit once an account exists: sign-in is the default mode
        self.app = AppTest.from_file(APP_PATH, default_timeout=120)
        self.app.run()

        self._fill("signin_user", "flowuser")
        self._fill("signin_pass", "wrong-password")
        self._submit("Sign in →")

        # Wrong password: still the sign-in form, with an error, never the sign-up form
        self.assertNotIn("Choose a username", self._input_labels())
        self.assertIn("Username", self._input_labels())
        self.assertTrue(any("incorrect" in e.value for e in self.app.error))

        self._fill("signin_pass", "flow-pass-1")
        self._submit("Sign in →")

        self.assertEqual(self.app.session_state["auth_user"], "flowuser")

    def test_creating_an_account_signs_in_once(self):
        self._fill("signup_user", "newbie")
        self._fill("signup_pass", "newbie-pass-1")
        self._fill("signup_pass2", "newbie-pass-1")
        self._submit("Create account →")

        self.assertEqual(self.app.session_state["auth_user"], "newbie")
        # And the workspace, not the gate, is what renders afterwards
        self.assertFalse(any("Create account" in b.label for b in self.app.button))


if __name__ == "__main__":
    unittest.main()
