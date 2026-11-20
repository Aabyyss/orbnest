"""
Recover a local account when the password is lost.

Run this from the project folder, on the machine that holds the data:

    python tools/reset_password.py            # lists accounts
    python tools/reset_password.py bella      # sets a new password for "bella"

Access to the filesystem is the proof of ownership; this is why the app itself
has no unauthenticated "forgot password" screen. Every signed-in device is
signed out after a reset.
"""

from __future__ import annotations

import argparse
import getpass
import sys
from pathlib import Path

# Make the project importable when run as a plain script.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from database.auth import list_users, reset_password  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Reset an Orbnest account password.")
    parser.add_argument("username", nargs="?", help="Account to reset")
    args = parser.parse_args()

    accounts = list_users()
    if not accounts:
        print("No accounts exist yet. Start the app and create one.")
        return 1

    if not args.username:
        print("Accounts on this device:")
        for account in accounts:
            last = account.get("last_login") or "never"
            print(f"  • {account['username']:<24} last signed in {last}")
        print("\nRun: python tools/reset_password.py <username>")
        return 0

    password = getpass.getpass("New password: ")
    confirm = getpass.getpass("Repeat new password: ")
    if password != confirm:
        print("Passwords do not match. Nothing changed.")
        return 1

    try:
        reset_password(args.username, password)
    except ValueError as exc:
        print(f"Error: {exc}")
        return 1

    print(f"Password updated for '{args.username}'. All devices were signed out.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
