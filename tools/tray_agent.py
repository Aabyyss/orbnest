"""
Orbnest tray agent — reminders that work with the browser closed.

Runs beside the app, wakes every minute, and asks ``services.reminder_engine``
whether anything is due for any account on this machine. Hydration reminders and
the once-a-day task digest arrive as Windows toasts; an optional tray icon gives
you "Open Orbnest", "Check now" and "Quit".

No new runtime dependency is required: toasts go through the Windows Runtime
from PowerShell, and the tray icon is drawn with ``pystray`` only when it is
installed (otherwise the agent runs quietly in the background). Start it with
``tray.bat``, or let it start with Windows:

    python tools/tray_agent.py --install-autostart

and undo that with ``--remove-autostart``.
"""

from __future__ import annotations

import argparse
import logging
import os
import subprocess
import sys
import tempfile
import threading
import time
import webbrowser
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional
from xml.sax.saxutils import escape

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

LOG_PATH = BASE_DIR / ".streamlit_logs" / "tray.log"
APP_URL = os.getenv("ORBNEST_URL", "http://localhost:8501")
DEFAULT_TICK_SECONDS = 60

# PowerShell's own AppUserModelID: toasts sent under it show without registering
# a Start-menu shortcut for Orbnest first.
_POWERSHELL_AUMID = (
    r"{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe"
)

_TOAST_SCRIPT = """
$ErrorActionPreference = 'Stop'
[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
[Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom, ContentType = WindowsRuntime] | Out-Null
$xml = New-Object Windows.Data.Xml.Dom.XmlDocument
$xml.LoadXml(@'
{payload}
'@)
$toast = New-Object Windows.UI.Notifications.ToastNotification $xml
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('{aumid}').Show($toast)
"""


# --------------------------------------------------------------------------- #
# Logging
# --------------------------------------------------------------------------- #

def _configure_logging(verbose: bool = False) -> logging.Logger:
    logger = logging.getLogger("orbnest.tray")
    if logger.handlers:
        return logger
    logger.setLevel(logging.DEBUG if verbose else logging.INFO)
    formatter = logging.Formatter("%(asctime)s %(levelname)-7s %(message)s", "%Y-%m-%d %H:%M:%S")

    stream = logging.StreamHandler(sys.stdout)
    stream.setFormatter(formatter)
    logger.addHandler(stream)

    try:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        handler = logging.FileHandler(LOG_PATH, encoding="utf-8")
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    except OSError:
        # A read-only install still gets console output.
        pass
    return logger


# --------------------------------------------------------------------------- #
# Notifications
# --------------------------------------------------------------------------- #

def toast_payload(title: str, message: str, account: str = "") -> str:
    """The ToastGeneric XML for one reminder, with everything escaped."""
    heading = f"{title} · {account}" if account else title
    return (
        "<toast><visual><binding template=\"ToastGeneric\">"
        f"<text>{escape(heading)}</text>"
        f"<text>{escape(message)}</text>"
        "</binding></visual></toast>"
    )


def send_toast(title: str, message: str, account: str = "", dry_run: bool = False) -> bool:
    """
    Shows a Windows toast. Returns False when it could not be shown, so callers
    can decide whether a console fallback is useful.
    """
    if dry_run or os.name != "nt":
        print(f"[toast] {title}{f' ({account})' if account else ''}: {message}")
        return False

    payload = toast_payload(title, message, account)
    script = _TOAST_SCRIPT.format(payload=payload, aumid=_POWERSHELL_AUMID)
    try:
        with tempfile.NamedTemporaryFile(
            "w", suffix=".ps1", delete=False, encoding="utf-8-sig"
        ) as handle:
            handle.write(script)
            script_path = handle.name
        try:
            subprocess.run(
                [
                    "powershell.exe",
                    "-NoProfile",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-File",
                    script_path,
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=25,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        finally:
            try:
                os.unlink(script_path)
            except OSError:
                pass
        return True
    except (OSError, subprocess.SubprocessError):
        print(f"[toast unavailable] {title}: {message}")
        return False


# --------------------------------------------------------------------------- #
# Agent
# --------------------------------------------------------------------------- #

class TrayAgent:
    """Polls the reminder engine and shows whatever is due."""

    def __init__(
        self,
        tick_seconds: int = DEFAULT_TICK_SECONDS,
        dry_run: bool = False,
        logger: Optional[logging.Logger] = None,
        on_reminder=None,
    ) -> None:
        self.tick_seconds = max(int(tick_seconds), 5)
        self.dry_run = dry_run
        self.log = logger or logging.getLogger("orbnest.tray")
        self.on_reminder = on_reminder
        self._seen: set = set()
        self._stop = threading.Event()
        self._check_now = threading.Event()

    # -- one pass ---------------------------------------------------------- #

    def tick(self, now: Optional[datetime] = None) -> List[Dict[str, Any]]:
        """Checks every account once and delivers anything new."""
        from services import reminder_engine

        try:
            reminders = reminder_engine.collect_all(now=now)
        except Exception as error:  # a broken account must not kill the agent
            self.log.warning("Reminder check failed: %s", error)
            return []

        delivered = []
        for reminder in reminders:
            key = reminder.get("key")
            if key and key in self._seen:
                continue
            if key:
                self._seen.add(key)
            self.log.info(
                "%s — %s (%s)",
                reminder["title"],
                reminder["message"],
                reminder.get("account") or "account",
            )
            send_toast(
                reminder["title"],
                reminder["message"],
                reminder.get("account", ""),
                dry_run=self.dry_run,
            )
            if self.on_reminder:
                try:
                    self.on_reminder(reminder)
                except Exception:
                    pass
            delivered.append(reminder)
        return delivered

    # -- loop -------------------------------------------------------------- #

    def stop(self) -> None:
        self._stop.set()

    def run(self) -> None:
        self.log.info("Tray agent watching for reminders every %ss", self.tick_seconds)
        while not self._stop.is_set():
            self.tick()
            # Wait, but wake early for a manual "check now".
            deadline = time.monotonic() + self.tick_seconds
            while time.monotonic() < deadline and not self._stop.is_set():
                if self._check_now.wait(timeout=1.0):
                    self._check_now.clear()
                    break

    def check_now(self) -> None:
        self._check_now.set()


# --------------------------------------------------------------------------- #
# Tray icon
# --------------------------------------------------------------------------- #

def _tray_image():
    """A small water-drop mark, drawn at run time (no image files to ship)."""
    from PIL import Image, ImageDraw

    size = 64
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.ellipse((10, 8, 54, 56), fill=(126, 176, 214, 255))
    draw.ellipse((22, 30, 34, 42), fill=(255, 255, 255, 210))
    return image


def build_icon(agent: TrayAgent, on_quit=None):
    """
    The tray icon, or ``None`` when ``pystray`` is not installed.

    Keeping it optional means the agent works on a bare Python install; the
    toasts are the feature that matters, the icon is the convenience.
    """
    try:
        import pystray
    except ImportError:
        return None

    def open_app(icon=None, item=None):
        webbrowser.open(APP_URL)

    def check(icon=None, item=None):
        agent.check_now()

    def quit_agent(icon=None, item=None):
        agent.stop()
        if on_quit:
            on_quit()
        if icon is not None:
            icon.stop()

    menu = pystray.Menu(
        pystray.MenuItem("Open Orbnest", open_app, default=True),
        pystray.MenuItem("Check reminders now", check),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Quit", quit_agent),
    )
    return pystray.Icon("orbnest", _tray_image(), "Orbnest reminders", menu)


# --------------------------------------------------------------------------- #
# Autostart
# --------------------------------------------------------------------------- #

_STARTUP_SCRIPT = """
$startup = [Environment]::GetFolderPath('Startup')
$link = Join-Path $startup 'Orbnest tray agent.lnk'
{action}
"""


def _run_powershell(lines: str) -> bool:
    script = _STARTUP_SCRIPT.format(action=lines)
    with tempfile.NamedTemporaryFile("w", suffix=".ps1", delete=False, encoding="utf-8-sig") as handle:
        handle.write(script)
        path = handle.name
    try:
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", path],
            capture_output=True,
            text=True,
            timeout=40,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if result.returncode != 0:
            print(result.stderr.strip() or "PowerShell failed.")
        return result.returncode == 0
    finally:
        try:
            os.unlink(path)
        except OSError:
            pass


def install_autostart() -> bool:
    """Adds a Startup-folder shortcut that launches the agent at sign-in."""
    target = BASE_DIR / "tray.bat"
    if not target.exists():
        print(f"Missing {target}; cannot create the shortcut.")
        return False
    return _run_powershell(
        "$shell = New-Object -ComObject WScript.Shell\n"
        "$shortcut = $shell.CreateShortcut($link)\n"
        f"$shortcut.TargetPath = '{target}'\n"
        f"$shortcut.WorkingDirectory = '{BASE_DIR}'\n"
        "$shortcut.Description = 'Orbnest reminder tray agent'\n"
        "$shortcut.Save()\n"
        "Write-Output $link"
    )


def remove_autostart() -> bool:
    return _run_powershell(
        "if (Test-Path $link) { Remove-Item $link; Write-Output 'removed' } "
        "else { Write-Output 'not installed' }"
    )


# --------------------------------------------------------------------------- #
# Entry point
# --------------------------------------------------------------------------- #

def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Orbnest tray agent: hydration and task reminders with the app closed."
    )
    parser.add_argument("--interval", type=int, default=DEFAULT_TICK_SECONDS, help="Seconds between checks (default 60).")
    parser.add_argument("--once", action="store_true", help="Check once, print what is due, then exit.")
    parser.add_argument("--dry-run", action="store_true", help="Print reminders instead of showing toasts.")
    parser.add_argument("--no-icon", action="store_true", help="Run without the tray icon.")
    parser.add_argument("--verbose", action="store_true", help="Log every account check.")
    parser.add_argument("--install-autostart", action="store_true", help="Start the agent at Windows sign-in.")
    parser.add_argument("--remove-autostart", action="store_true", help="Undo --install-autostart.")
    args = parser.parse_args(argv)

    if args.install_autostart:
        return 0 if install_autostart() else 1
    if args.remove_autostart:
        return 0 if remove_autostart() else 1

    logger = _configure_logging(args.verbose)
    agent = TrayAgent(tick_seconds=args.interval, dry_run=args.dry_run, logger=logger)

    if args.once:
        due = agent.tick()
        if not due:
            print("Nothing due right now.")
        return 0

    icon = None
    if not args.no_icon:
        icon = build_icon(agent, on_quit=lambda: None)
        if icon is None:
            logger.info("pystray is not installed — running in the background without an icon.")

    if icon is not None:
        thread = threading.Thread(target=agent.run, daemon=True)
        thread.start()
        try:
            icon.run()
        finally:
            agent.stop()
        return 0

    try:
        agent.run()
    except KeyboardInterrupt:
        print("\nOrbnest tray agent stopped.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
