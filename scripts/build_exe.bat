@echo off
cd /d "%~dp0\.."
if not exist ".venv\Scripts\python.exe" (
  echo Create venv first: py -3 -m venv .venv
  pause
  exit /b 1
)
call .venv\Scripts\activate.bat
pip install -r requirements.txt pyinstaller -q
python scripts\build_app.py
if errorlevel 1 pause
echo.
echo Output: dist\WaCap.exe  and  dist\data\
pause
