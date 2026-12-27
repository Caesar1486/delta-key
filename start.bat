@echo off
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
    py -3 delta_key.py %*
) else (
    python delta_key.py %*
)
if errorlevel 1 pause