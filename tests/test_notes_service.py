"""
Unit Tests for iPad-Style Notes Service
"""

import tempfile
import unittest
from pathlib import Path
import database.connection as _connection

_TEST_ROOT = Path(tempfile.mkdtemp(prefix="orbnest-notes-tests-"))
_connection.set_active_db(_TEST_ROOT / "test.db")

from database.schema import init_db
from database.connection import db_session
from services.notes_service import (
    create_note,
    get_all_notes,
    get_note_by_id,
    update_note,
    delete_note,
    toggle_pin_note,
    get_folders,
)


class TestNotesService(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()

    def setUp(self):
        with db_session() as conn:
            conn.execute("DELETE FROM notes")

    def test_create_and_get_note(self):
        nid = create_note(title="Project Launch", content="Deliverables for Monday", folder="Work")
        self.assertIsInstance(nid, int)

        note = get_note_by_id(nid)
        self.assertIsNotNone(note)
        self.assertEqual(note["title"], "Project Launch")
        self.assertEqual(note["content"], "Deliverables for Monday")
        self.assertEqual(note["folder"], "Work")
        self.assertEqual(note["is_pinned"], 0)

    def test_update_and_pin_note(self):
        nid = create_note(title="Draft", content="Initial draft")
        update_note(nid, title="Revised Draft", content="Updated text")

        updated = get_note_by_id(nid)
        self.assertEqual(updated["title"], "Revised Draft")
        self.assertEqual(updated["content"], "Updated text")

        toggle_pin_note(nid)
        pinned = get_note_by_id(nid)
        self.assertEqual(pinned["is_pinned"], 1)

    def test_delete_note(self):
        nid = create_note(title="Temp Note")
        self.assertTrue(delete_note(nid))
        self.assertIsNone(get_note_by_id(nid))

    def test_search_notes(self):
        create_note(title="Meeting Notes", content="Discussed budget")
        create_note(title="Shopping List", content="Milk, eggs, coffee")

        results = get_all_notes(search="budget")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["title"], "Meeting Notes")


if __name__ == "__main__":
    unittest.main()
