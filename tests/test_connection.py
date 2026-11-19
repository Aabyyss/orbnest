"""
Unit Tests for Per-Session Database Routing

Two accounts signed in at the same time must never read each other's data, so
the active database path has to be per-thread rather than a process global.
"""

import sqlite3
import tempfile
import threading
import unittest
from pathlib import Path

import database.connection as connection


class TestActiveDatabaseRouting(unittest.TestCase):
    def test_each_thread_keeps_its_own_database(self):
        root = Path(tempfile.mkdtemp(prefix="command-center-threads-"))
        paths = {"alice": root / "alice.db", "bob": root / "bob.db"}
        barrier = threading.Barrier(2)
        seen: dict[str, str] = {}
        errors: list[str] = []

        def worker(name: str) -> None:
            try:
                connection.set_active_db(paths[name])
                barrier.wait()  # both threads have now claimed a database
                with connection.db_session() as conn:
                    conn.execute("CREATE TABLE IF NOT EXISTS marker (v TEXT)")
                    conn.execute("INSERT INTO marker VALUES (?)", (name,))
                barrier.wait()  # both writes are committed
                with connection.db_session() as conn:
                    seen[name] = conn.execute("SELECT v FROM marker").fetchone()[0]
            except Exception as exc:  # pragma: no cover - surfaced via assertion
                errors.append(f"{name}: {exc}")

        threads = [threading.Thread(target=worker, args=(name,)) for name in paths]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=20)

        self.assertEqual(errors, [])
        self.assertEqual(seen, {"alice": "alice", "bob": "bob"})

        # And the rows really landed in separate files
        with sqlite3.connect(str(paths["alice"])) as conn:
            self.assertEqual(conn.execute("SELECT v FROM marker").fetchall(), [("alice",)])
        with sqlite3.connect(str(paths["bob"])) as conn:
            self.assertEqual(conn.execute("SELECT v FROM marker").fetchall(), [("bob",)])

    def test_main_thread_path_survives_a_worker_switch(self):
        root = Path(tempfile.mkdtemp(prefix="command-center-route-"))
        main_db = root / "main.db"
        connection.set_active_db(main_db)

        def other() -> None:
            connection.set_active_db(root / "other.db")

        thread = threading.Thread(target=other)
        thread.start()
        thread.join(timeout=10)

        self.assertEqual(connection.active_db_path(), main_db)


if __name__ == "__main__":
    unittest.main()
