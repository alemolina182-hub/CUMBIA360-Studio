# v0.11.0 SDK integration — Linux verified revision
Official complete SDK: https://www.steinberg.net/vst3sdk
Or git clone --recursive https://github.com/steinbergmedia/vst3sdk.git
Use CMake 3.25+ and Visual Studio C++ x64. Run build_sdk_windows.bat with the SDK root as argument. The separate build-sdk directory prevents accidental reuse of core-only CMake cache. Windows compilation remains unverified. SDK is not bundled.

## SDK 3.8.1 build 84 — verified Linux revision
Platform module source now linked explicitly. Linux Release build and ADelay factory/component probe succeeded. The bridge prefers build-sdk over build. Windows/macOS branches are untested. No process() calls, controller initialization, preset application or GUI yet. SDK and sample binaries are external. To repeat: configure native with C360_VST3_SDK and C360_REQUIRE_SDK=ON; build; run ctest. Build official adelay separately with SDK plugin examples enabled and VSTGUI disabled. Set C360_REAL_PLUGIN to its bundle path and run python -m unittest test_sdk_real. Core-only tests test_native_bridge require a core-only executable and were not rerun against SDK mode.
