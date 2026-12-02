@echo off
rem Starts the Orbnest tray agent: reminders while the browser is closed.
cd /d "%~dp0"
python tools\tray_agent.py %*
if errorlevel 1 pause
