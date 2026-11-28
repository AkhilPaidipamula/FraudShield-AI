@echo off
setlocal
pushd "%~dp0"
where node.exe >nul 2>nul || goto :need_node
where npm.cmd >nul 2>nul || goto :need_node
if not exist ".venv\Scripts\python.exe" (
  py -3.12 -m venv .venv
  if errorlevel 1 goto :need_python
)
".venv\Scripts\python.exe" -m pip install -r backend\requirements.txt
if errorlevel 1 goto :failed
if not exist frontend\node_modules\next\package.json (
  call npm.cmd --prefix frontend ci
  if errorlevel 1 goto :failed
)
if not exist .env copy /Y .env.example .env >nul
set NEXT_TELEMETRY_DISABLED=1
".venv\Scripts\python.exe" -m scripts.local_start --check
if errorlevel 1 goto :failed
start "FraudShield API" cmd /k .venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
start "FraudShield web" cmd /k npm.cmd --prefix frontend run dev -- --hostname 127.0.0.1 --port 3000
".venv\Scripts\python.exe" -m scripts.local_start --wait
if errorlevel 1 goto :failed
start "" http://localhost:3000
popd
exit /b 0
:need_node
echo Install Node.js 22.13 or newer, reopen the folder, then run this file again.
goto :failed
:need_python
echo Install 64-bit Python 3.12 with the Python launcher enabled.
:failed
echo Check the message above. Detailed setup instructions are in README.md.
pause
popd
exit /b 1
