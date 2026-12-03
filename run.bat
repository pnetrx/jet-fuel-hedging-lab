@echo off
REM One-command launcher for Windows: creates .venv, installs requirements, starts the app.
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe py -m venv .venv
.venv\Scripts\python -m pip install -q --upgrade pip
.venv\Scripts\python -m pip install -q -r requirements.txt
.venv\Scripts\python -m streamlit run app.py %*
