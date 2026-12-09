@echo off
REM Double-click this file in File Explorer to start the weather agent.
REM First run: creates a private Python setup in .venv and installs the Anthropic library.
cd /d "%~dp0"
where py >nul 2>nul || (echo Python is not installed. Get it from https://www.python.org/downloads/ and try again. & pause & exit /b 1)
if not exist .venv (
  echo First run: setting things up, about a minute...
  py -3 -m venv .venv || (pause & exit /b 1)
  .venv\Scripts\pip install -q -r requirements.txt || (pause & exit /b 1)
)
.venv\Scripts\python weather_agent.py
pause
