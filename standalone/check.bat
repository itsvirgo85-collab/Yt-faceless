@echo off
REM Standalone health check launcher (Windows).
REM Double-click to run. Works from anywhere: %~dp0 is the folder
REM this .bat lives in (standalone\), so the repo root is its parent.
REM Requires: Python 3.11+ on PATH and ffmpeg on PATH.
REM Optional deps are reported by the check itself; install them with:
REM   pip install -r standalone\requirements-standalone.txt
cd /d "%~dp0.."
python standalone\check_system.py %*
echo.
pause
