@echo off
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 scripts\launch_geofleet.py
) else (
  python scripts\launch_geofleet.py
)
if %errorlevel% neq 0 pause

