"""
Backup & restore for one account.

The whole account lives in a single SQLite file, so a backup is that file plus a
small manifest. Restores are deliberately conservative:

  * the archive must carry a manifest for the same account;
  * the database inside it must pass ``PRAGMA integrity_check``;
  * the live database is copied to ``<name>.pre-restore-<timestamp>.db`` first.

A bad archive therefore fails before anything is replaced.
"""

from __future__ import annotations

import io
import json
import sqlite3
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any

from database.connection import active_db_path

BACKUP_FORMAT = 1
MANIFEST_NAME = "manifest.json"
DB_NAME = "account.db"
REQUIRED_TABLES = ("tasks", "expenses", "habits", "study_sessions")


def _manifest(username: str) -> dict[str, Any]:
    from database.migrations import current_version

    path = active_db_path()
    try:
        conn = sqlite3.connect(str(path))
        try:
            version = current_version(conn)
        finally:
            conn.close()
    except sqlite3.Error:
        version = 0
    return {
        "format": BACKUP_FORMAT,
        "app": "Orbnest",
        "username": username,
        "database": path.name,
        "schema_version": version,
        "created_at": datetime.now().isoformat(timespec="seconds"),
    }


def build_backup_bytes(username: str) -> bytes:
    """Zips the active account database with a manifest, ready to download."""
    path = active_db_path()
    if not path.exists():
        raise FileNotFoundError(f"No database found at {path}.")

    buffer = io.BytesIO()
    tmp_path = path.with_suffix(".backup-tmp.db")
    tmp_path.unlink(missing_ok=True)
    try:
        # The backup API includes committed WAL pages, unlike a plain file copy.
        source = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        target = sqlite3.connect(str(tmp_path))
        try:
            source.backup(target)
        finally:
            target.close()
            source.close()

        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr(MANIFEST_NAME, json.dumps(_manifest(username), indent=2))
            archive.write(tmp_path, DB_NAME)
    finally:
        tmp_path.unlink(missing_ok=True)

    try:
        from services.preferences import set_setting

        set_setting("last_backup_at", datetime.now().strftime("%Y-%m-%d %H:%M"))
    except Exception:
        pass  # The archive itself is what matters, not the timestamp.

    return buffer.getvalue()


def backup_filename(username: str) -> str:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    safe_user = "".join(ch for ch in (username or "account") if ch.isalnum() or ch in "-_") or "account"
    return f"orbnest-{safe_user}-{stamp}.zip"


def _read_archive(data: bytes) -> tuple[dict[str, Any], bytes]:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        names = set(archive.namelist())
        if MANIFEST_NAME not in names or DB_NAME not in names:
            raise ValueError("That file is not an Orbnest backup (manifest or database missing).")
        manifest = json.loads(archive.read(MANIFEST_NAME).decode("utf-8"))
        return manifest, archive.read(DB_NAME)


def inspect_backup(data: bytes) -> dict[str, Any]:
    """Reads a backup's manifest without touching the live database."""
    manifest, payload = _read_archive(data)
    manifest = dict(manifest)
    manifest["size_bytes"] = len(payload)
    return manifest


def restore_backup_bytes(username: str, data: bytes) -> dict[str, Any]:
    """
    Replaces the active account database with a backup.

    Returns a summary dict; raises ValueError for anything that looks wrong.
    """
    manifest, payload = _read_archive(data)

    backup_user = str(manifest.get("username", "")).strip().lower()
    if backup_user and backup_user != (username or "").strip().lower():
        raise ValueError(
            f"This backup belongs to '{manifest.get('username')}', not '{username}'."
        )

    live_path = active_db_path()
    live_path.parent.mkdir(parents=True, exist_ok=True)
    incoming_path = live_path.with_suffix(".restore-incoming.db")

    try:
        incoming_path.write_bytes(payload)
        check = sqlite3.connect(str(incoming_path))
        try:
            integrity = check.execute("PRAGMA integrity_check").fetchone()
            if not integrity or integrity[0] != "ok":
                raise ValueError("The backup's database is damaged (integrity check failed).")
            tables = {
                row[0]
                for row in check.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
            }
        finally:
            check.close()
        missing = [t for t in REQUIRED_TABLES if t not in tables]
        if missing:
            raise ValueError(f"The backup is missing required tables: {', '.join(missing)}.")

        safety_path = live_path.with_name(
            f"{live_path.stem}.pre-restore-{datetime.now().strftime('%Y%m%d-%H%M%S')}.db"
        )
        live_existed = live_path.exists()
        if live_existed:
            source = sqlite3.connect(f"file:{live_path}?mode=ro", uri=True)
            safety = sqlite3.connect(str(safety_path))
            try:
                source.backup(safety)
            finally:
                safety.close()
                source.close()

        incoming = sqlite3.connect(str(incoming_path))
        target = sqlite3.connect(str(live_path))
        try:
            incoming.backup(target)
        finally:
            target.close()
            incoming.close()
    finally:
        incoming_path.unlink(missing_ok=True)

    return {
        "username": manifest.get("username"),
        "created_at": manifest.get("created_at"),
        "safety_copy": safety_path.name if live_existed else "",
    }
