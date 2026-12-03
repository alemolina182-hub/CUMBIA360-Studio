# C360 Windows build v0.11.4b
1. Extract this source ZIP and upload its contents (including hidden .github directory) to a GitHub repository you control.
2. Enable Actions if necessary. Select Actions > C360 Windows x64 > Run workflow.
3. Enter an official Steinberg vst3sdk tag or commit for SDK 3.8.x. Use the official repository's Tags page to verify the ref. No remote tag was verified here.
4. When the run succeeds, download C360-v0.11.4b-win-x64 from Artifacts. Extract the inner portable ZIP and run CUMBIA360Studio.exe; keep _internal alongside it.
Local alternative: use build_portable_windows.bat with the extracted SDK 3.8.1 path, as documented in WINDOWS_PACKAGING.md.
The CI builds x64, runs native CTest, packages Python and resources, verifies frozen imports, SDK status and HTTP UI, then publishes ZIP and SHA256. It does not test Kontakt, physical MIDI, graphical editor, or RAR extraction. libarchive remains external. No Windows build has been executed here. Do not distribute proprietary sample libraries or plugins.
