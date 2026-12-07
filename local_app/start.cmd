@echo off
cd /d "%~dp0\.."
if not exist "local_app\.venv\Scripts\python.exe" (
  echo First create the environment: py -3.12 -m venv local_app\.venv
  echo Then install: local_app\.venv\Scripts\python.exe -m pip install -r requirements.txt
  exit /b 1
)
local_app\.venv\Scripts\python.exe local_app\server.py --port 8912
