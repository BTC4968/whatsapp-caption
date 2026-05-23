@echo off
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo Creating virtual environment...
  py -3 -m venv .venv
  if errorlevel 1 (
    echo Failed: install Python 3.10+ from https://www.python.org/downloads/
    pause
    exit /b 1
  )
  call .venv\Scripts\activate.bat
  python -m pip install --upgrade pip
  pip install -r requirements.txt
  pip install -e .
  python scripts\download_model.py
  if errorlevel 1 (
    echo Model download failed. See SETUP.md for manual steps.
    pause
    exit /b 1
  )
) else (
  call .venv\Scripts\activate.bat
)

python -m wacap %*
if errorlevel 1 pause
