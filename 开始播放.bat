@echo off
chcp 65001 >nul
cd /d "%~dp0"
where python >nul 2>nul
if %errorlevel%==0 (
  python player_server.py
  goto :end
)
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 player_server.py
  goto :end
)
echo Python 3 not found. Please install Python, then run this file again.
pause
:end
