@echo off
cd /d "%~dp0"
if not exist .venv (
  echo Creating the virtual environment...
  py -m venv .venv
  .venv\Scripts\python -m pip install -r requirements.txt
)
.venv\Scripts\streamlit run app.py
