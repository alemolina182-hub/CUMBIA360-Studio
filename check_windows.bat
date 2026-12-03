@echo off
cd /d "%~dp0"
python --version
if errorlevel 1 exit /b 1
if not exist ".venv\Scripts\python.exe" (
 echo Run iniciar_windows.bat first.
 exit /b 1
)
".venv\Scripts\python.exe" -c "import numpy, scipy, soundfile, sounddevice, mido; print('Dependencies OK'); print('MIDI:',mido.get_output_names()); print(sounddevice.query_devices())"
pause
