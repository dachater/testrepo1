#!/bin/bash
# Double-click this file in Finder to start the weather agent.
# First run: creates a private Python setup in .venv and installs the Anthropic library.
cd "$(dirname "$0")" || exit 1
if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 is not installed. Get it from https://www.python.org/downloads/ and try again."
  read -r -p "Press Enter to close."; exit 1
fi
if [ ! -d .venv ]; then
  echo "First run: setting things up (about a minute)..."
  python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt || { read -r -p "Setup failed. Press Enter to close."; exit 1; }
fi
.venv/bin/python weather_agent.py
read -r -p "Press Enter to close."
