#!/usr/bin/env bash
# One-command launcher: creates .venv if needed, installs requirements, starts the app
# with the venv's own Python (so Anaconda or other global installs can't interfere).
set -e
cd "$(dirname "$0")"
[ -x .venv/bin/python ] || python3 -m venv .venv
.venv/bin/python -m pip install -q --upgrade pip
.venv/bin/python -m pip install -q -r requirements.txt
.venv/bin/python -m streamlit run app.py "$@"
