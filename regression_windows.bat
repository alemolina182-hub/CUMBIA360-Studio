@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Run iniciar_windows.bat first.
 exit /b 1
)
".venv\Scripts\python.exe" run_regression.py %*
exit /b %errorlevel%
