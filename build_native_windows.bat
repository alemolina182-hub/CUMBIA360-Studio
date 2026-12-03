@echo off
cd /d "%~dp0"
if "%~1"=="" (
 cmake -S native -B native/build -A x64
) else (
 cmake -S native -B native/build -A x64 "-DC360_VST3_SDK=%~1"
)
if errorlevel 1 exit /b 1
cmake --build native/build --config Release
if errorlevel 1 exit /b 1
ctest --test-dir native/build -C Release --output-on-failure
