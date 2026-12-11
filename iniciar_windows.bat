@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe py -m venv .venv
if errorlevel 1 exit /b 1
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 exit /b 1
set AGENDAUBS_DEMO=1
set AGENDAUBS_AUTO_SEED=1
set AGENDAUBS_DB=agendaubs_v2.db
set AGENDAUBS_WORKER=0
echo Abra http://127.0.0.1:8000 no navegador
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
pause
