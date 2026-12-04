# I9.7d.3a — Source merge (v0.12.0-dev)
Studio v0.11.4c is the root. Mobile I9.7d.2d lives under drum_web; desktop I9.7d.1 under drum_desktop/I97d1 and must run in a separate process. Do not add that directory to Studio sys.path. Existing server API and native source unchanged. Navigation links and PyInstaller resource list updated; no EXE built.

Portable formats: Studio .c360bank uses manifest.json (format c360bank, version 1, instrument pairs and slot plans); drum .c360bank uses project.json (version 2, WAV assets and edit parameters). Not interchangeable. Keep separate import UI; future format dispatch should inspect manifest, not extension. Drum HDR uses individual MIDI note zones; Studio motor/validate.py requires contiguous coverage 0–127, so do not pass drum banks through the melodic validator or transfer route without a dedicated audit. No device writes added.

Run python server.py and open http://127.0.0.1:8765/. The drum link opens the existing web editor on the same server. Desktop editor remains standalone reference. PWA service worker restricted to drum_web scope. Windows spec includes runtime web resources only, not desktop reference or test fixtures. Existing dependency files already include numpy/scipy/soundfile; no new runtime dependency for web module.

Validation: see merge_validation.log. HTTP checks use an ephemeral loopback port. No actual browser, Windows packaging, VST3 or FM-1 validation in this stage. Next: unified navigation and format-aware handoff, then shared pipeline and slot manager.
