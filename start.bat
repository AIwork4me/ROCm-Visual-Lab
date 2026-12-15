@echo off
setlocal
cd /d "%~dp0"
set "LAB=%CD%"
if exist "%LAB%\.git" if not exist "%LAB%\.venv\Scripts\python.exe" for /f "delims=" %%G in ('git rev-parse --git-common-dir') do for %%D in ("%%G\..") do set "LAB=%%~fD"
set "PY=%LAB%\.venv\Scripts\python.exe"
set "VDS=%LOCALAPPDATA%\VoiceDesignStudio"
if not defined RVL_STUDIO for %%D in ("%LAB%\..\VoiceDesignStudio") do set "RVL_STUDIO=%%~fD"
if not exist "%PY%" set "PY=%RVL_STUDIO%\.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=%VDS%\env\Scripts\python.exe"
if not exist "%PY%" (
 echo Python environment missing. Run VoiceDesignStudio setup.bat first. See shorts/guide.md
 if "%~1"=="" pause
 exit /b 1
)
set "PATH=%LAB%\.tools;%VDS%\tools;%PATH%"
if not defined RVL_MODELS set "RVL_MODELS=%LAB%\.models"
if not exist "%RVL_MODELS%" set "RVL_MODELS=%VDS%\models"
if not defined VDS_MODELS if exist "%RVL_STUDIO%\.models" set "VDS_MODELS=%RVL_STUDIO%\.models"
if not defined VDS_MODELS if exist "%VDS%\models" set "VDS_MODELS=%VDS%\models"
set "PYTHONUTF8=1"
if not exist "output\shorts" mkdir "output\shorts"
if not exist "output\shorts\dictionary.json" if exist "%LAB%\assets\voices\F01\pronunciation_dictionary_v1.8.0.json" copy /b "%LAB%\assets\voices\F01\pronunciation_dictionary_v1.8.0.json" "output\shorts\dictionary.json" >nul

"%PY%" -m shorts.launch %1
if errorlevel 1 (
 if "%~1"=="" pause
 exit /b 1
)
