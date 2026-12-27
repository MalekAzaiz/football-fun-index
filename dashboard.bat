@echo off
rem Opens the dashboard in the browser. Close this window to stop it.
cd /d "%~dp0"
uv run poe dashboard
if errorlevel 1 pause
