@echo off
setlocal
cd /d "%~dp0"
set "LAB=%CD%"
if not exist "%LAB%\.venv\Scripts\python.exe" for /f "delims=" %%G in ('git rev-parse --git-common-dir') do for %%D in ("%%G\..") do set "LAB=%%~fD"
if not exist "%LAB%\.venv\Scripts\python.exe" (
 echo Python environment missing. See shorts/guide.md
 pause
 exit /b 1
)
set "PATH=%LAB%\.tools;%PATH%"
set "RVL_MODELS=%LAB%\.models"
set "PYTHONUTF8=1"
if not exist "output\shorts" mkdir "output\shorts"
if not exist "output\shorts\dictionary.json" if exist "%LAB%\assets\voices\F01\pronunciation_dictionary_v1.8.0.json" copy /b "%LAB%\assets\voices\F01\pronunciation_dictionary_v1.8.0.json" "output\shorts\dictionary.json" >nul

"%LAB%\.venv\Scripts\python.exe" -m shorts.launch %1
if errorlevel 1 pause
