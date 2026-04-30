@echo off
REM Run Uvicorn with SSL using cert.pem and key.pem in this folder
SETLOCAL
set APP_DIR=%~dp0venv
set PY=%APP_DIR%\Scripts\python.exe

if not exist "%~dp0cert.pem" (
  echo cert.pem not found in %~dp0
  echo Please create cert.pem and key.pem in this folder. See README_HTTPS.md
  pause
  exit /b 1
)
if not exist "%~dp0key.pem" (
  echo key.pem not found in %~dp0
  echo Please create cert.pem and key.pem in this folder. See README_HTTPS.md
  pause
  exit /b 1
)

"%PY%" -m uvicorn main:app --reload --app-dir "%APP_DIR%" --ssl-keyfile "%~dp0key.pem" --ssl-certfile "%~dp0cert.pem"

ENDLOCAL
