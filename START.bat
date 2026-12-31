@echo off
setlocal
cd /d "%~dp0"
if not exist "runtime\python.exe" goto source
"runtime\python.exe" launch.py
goto done
:source
if exist ".venv\Scripts\python.exe" goto deps
py -3 -m venv .venv
if errorlevel 1 goto failed
:deps
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" launch.py
:done
if not errorlevel 1 exit /b 0
:failed
echo Extract the entire ZIP before starting. Source builds require Python 3.10+ and internet.
pause
exit /b 1
