@echo off
title AI Personal Command Center
cd /d "%~dp0"

echo =====================================================================
echo                AI-POWERED PERSONAL COMMAND CENTER
echo =====================================================================
echo.
echo Initializing Command Center launcher...
echo.

python launcher.py

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [ERROR] Launcher exited with status code: %ERRORLEVEL%
)

echo.
echo Application session closed.
pause
