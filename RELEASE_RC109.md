# CUMBIA 360 Studio v0.10.9 RC

## Windows preparation
Install Python 3.11/3.12, CMake, Visual Studio Build Tools with C++ desktop workload, and Node.js for regression. Extract the ZIP to a writable directory. Run `build_native_windows.bat`, then `iniciar_windows.bat`. Open http://localhost:8765. RAR/NCW import additionally needs the extraction dependencies described in README. Windows has not been tested here.

For regression, from the activated virtual environment run `python run_regression.py --fixtures PATH` with the original private test archives, NKI files, RAR and ConvertWithMoss ZIP. Without fixtures the synthetic suite runs and fixture tests skip. Do not distribute private samples. The runner uses temporary databases and refuses an occupied HTTP port. `--sdk PATH` enables the optional SDK build, not real plugin rendering.

## Release gates
- Linux core-only build and automated regression: see TEST_RC109.txt.
- Real SDK build, plugin state/GUI, audio processing, MIDI mapping: outstanding.
- Windows installation and browser/device testing: outstanding.
- Physical FM-1 playback and transfer verification: outstanding.
- NKB and commercial VSTPRESET compatibility: outstanding.
- No standalone EXE or firmware modification. This is a source RC, not v1.0.
