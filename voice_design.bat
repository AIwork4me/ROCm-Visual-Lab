@echo off
cd /d "%~dp0"
set PYTHONUTF8=1
if not exist ".venv\Scripts\python.exe" goto failed
".venv\Scripts\python.exe" voice_design.py --open
if errorlevel 1 goto failed
exit /b
:failed
start "" "vds_help.html"
