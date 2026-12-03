@echo off
cd /d "%~dp0"
python --version
if errorlevel 1 goto fail
if not exist ".venv\Scripts\python.exe" python -m venv .venv
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m pip install -r requirements.txt -r requirements-autosampler.txt
if errorlevel 1 goto fail
echo Abre http://localhost:8765 en Chrome o Edge
".venv\Scripts\python.exe" server.py
pause
exit /b %errorlevel%
:fail
echo Error de preparacion. Revisa Python y las dependencias.
pause
exit /b 1
