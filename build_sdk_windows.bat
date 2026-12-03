@echo off
setlocal
cd /d "%~dp0"
if "%~1"=="" (
 echo Usage: build_sdk_windows.bat "C:\path\to\vst3sdk"
 exit /b 1
)
cmake -S native -B native/build-sdk -A x64 "-DC360_VST3_SDK=%~1" -DC360_REQUIRE_SDK=ON
if errorlevel 1 exit /b 1
cmake --build native/build-sdk --config Release
if errorlevel 1 exit /b 1
ctest --test-dir native/build-sdk -C Release --output-on-failure
if errorlevel 1 exit /b 1
native\build-sdk\Release\c360_native.exe --status | findstr /R /C:"SDK$"
if errorlevel 1 exit /b 1
