"""
Application Launcher
Starts the Streamlit application server, handles port conflicts,
and automatically opens the default web browser.
"""

import sys
import os
import time
import socket
import subprocess
import threading
import webbrowser
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
PORT = 8501
URL = f"http://localhost:{PORT}"


def is_port_in_use(port: int) -> bool:
    """Checks whether the given port is actively bound and listening."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(1.0)
        return s.connect_ex(("127.0.0.1", port)) == 0


def kill_process_on_port(port: int) -> bool:
    """Terminates any process holding the specified port on Windows."""
    try:
        cmd = f"netstat -ano | findstr :{port}"
        output = subprocess.check_output(cmd, shell=True, text=True, stderr=subprocess.DEVNULL)
        pids = set()
        cur_pid = str(os.getpid())
        for line in output.strip().splitlines():
            if "LISTENING" in line:
                parts = line.strip().split()
                if len(parts) >= 5:
                    pids.add(parts[-1])
        for pid in pids:
            if pid and pid != "0" and pid != cur_pid:
                subprocess.run(f"taskkill /PID {pid} /F", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except Exception:
        return False


def main():
    print("=" * 65)
    print("         ⚡ AI-POWERED PERSONAL COMMAND CENTER")
    print("=" * 65)
    print()

    # If port is in use, clean it up to ensure clean launch
    if is_port_in_use(PORT):
        print(f"[INFO] Port {PORT} is currently in use by an earlier session.")
        print(f"Cleaning up port {PORT} for a fresh start...")
        kill_process_on_port(PORT)
        time.sleep(1.0)

    print("Starting Streamlit executive server...")
    print(f"Opening dashboard at: {URL}")
    print()
    print("Press Ctrl+C in this terminal when you wish to stop.")
    print("=" * 65)
    print()

    # Open browser once server is ready
    def open_browser():
        time.sleep(2.0)
        webbrowser.open(URL)

    threading.Thread(target=open_browser, daemon=True).start()

    # Run Streamlit directly
    cmd = [sys.executable, "-m", "streamlit", "run", "app.py", "--server.port", str(PORT)]
    try:
        proc = subprocess.run(cmd, cwd=str(BASE_DIR))
        sys.exit(proc.returncode)
    except KeyboardInterrupt:
        print("\nCommand Center stopped by user.")
        sys.exit(0)


if __name__ == "__main__":
    main()
