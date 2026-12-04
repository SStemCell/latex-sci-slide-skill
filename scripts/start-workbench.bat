@echo off
rem Start the layout workbench on a demo project (creates demo/ if missing).
setlocal
chcp 65001 >nul
set "ROOT=%~dp0.."
set "DEMO=%ROOT%\demo"

set "PY=python"
where py >nul 2>nul
if not errorlevel 1 set "PY=py -3"

%PY% --version >nul 2>nul
if errorlevel 1 (
  echo [x] Python 3.9+ not found on PATH.
  pause
  exit /b 1
)

if not exist "%DEMO%\deck.json" (
  echo [*] Creating demo project at "%DEMO%" ...
  %PY% "%ROOT%\deck.py" init "%DEMO%"
  if errorlevel 1 (
    echo [x] init failed.
    pause
    exit /b 1
  )
)

echo [*] Workbench: http://127.0.0.1:8772/
start "" http://127.0.0.1:8772/
%PY% -u "%ROOT%\deck.py" serve "%DEMO%" 8772
pause
