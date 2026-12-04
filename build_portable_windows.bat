@echo off
setlocal
cd /d "%~dp0"
if "%~1"=="" (echo Usage: build_portable_windows.bat "C:\path\to\vst3sdk" & exit /b 1)
call build_sdk_windows.bat "%~1"
if errorlevel 1 exit /b 1
py -3.11 -m venv .packvenv
if errorlevel 1 exit /b 1
call .packvenv\Scripts\activate.bat
python -m pip install -r requirements.txt -r requirements-autosampler.txt pyinstaller==6.11.1
if errorlevel 1 exit /b 1
python -m pip freeze > BUILD_DEPENDENCIES.txt
if errorlevel 1 exit /b 1
python sync_version.py
if errorlevel 1 exit /b 1
python -m PyInstaller --noconfirm --clean c360.spec
if errorlevel 1 exit /b 1
dist\CUMBIA360Studio\_internal\native\c360_native.exe --status | findstr /R /C:"SDK$"
if errorlevel 1 exit /b 1
dist\CUMBIA360Studio\CUMBIA360Studio.exe --self-test
if errorlevel 1 exit /b 1
echo Portable build: dist\CUMBIA360Studio
