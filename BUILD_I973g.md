# I9.7d.3g — Windows build candidate
Source-only build candidate. Linux host cannot produce or execute the Windows PyInstaller distribution. No GitHub workflow was dispatched. Firmware unchanged.

## GitHub Actions
Upload the extracted source tree (including hidden `.github/workflows/windows.yml`) to your repository. Open Actions → C360 Windows x64 → Run workflow. Enter a verified official VST3 SDK tag or commit (3.8.x). Download artifact `C360-v0.12.0-dev-I973g-win-x64` only after success. Extract the nested portable ZIP and retain the entire CUMBIA360Studio directory including `_internal`. Run CUMBIA360Studio.exe --self-test in PowerShell, then launch normally.

## Local build
Windows x64, Python 3.11 x64, VS 2022 C++ Build Tools, CMake, complete official SDK with submodules. From cmd run `build_portable_windows.bat "C:\path\to\vst3sdk"`. Output: `dist\CUMBIA360Studio\CUMBIA360Studio.exe`. Run `py -3.11 release_check.py dist/CUMBIA360Studio --execute` afterwards.

## Validation
31 required runtime resources, 53 source data files selected by packaging contract. Nine source tests passed, including mock PE architecture checks, mocked SDK/dependencies, HTTP routes and navigation. No actual PE, SDK build, frozen runtime, Kontakt, Web MIDI or physical FM-1 tested. Kontakt and libarchive dependencies remain separate. The desktop reference editor is not bundled; the web Drum Builder is included. No installer or signing. The workflow records the SDK commit and ZIP SHA256. Dependencies other than PyInstaller are not fully pinned.
