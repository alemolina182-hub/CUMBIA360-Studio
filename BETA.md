# CUMBIA 360 Studio v0.9.0 Beta candidate

Windows: install Python 3.10+ and run iniciar_windows.bat. Open http://localhost:8765. Back up ~/.c360 before upgrading. The launcher creates a virtual environment; it is not a standalone installer. RAR import may require native libarchive (see README.txt).

Instrument Editor: open a matching HDR/BIN pair, select a zone, choose loop start/end (inclusive) by clicking the waveform or entering frame indices, choose mode, apply, audition and export. The original header can be restored. Audio data is unchanged; the ADPCM decoder state at the new loop start is recomputed. Preview is approximate and does not emulate firmware release behavior. No automatic crossfade is applied to manual edits. Import the edited pair in Workbench to save it in the library. Keep original files.

AutoSampler: configure a virtual MIDI output and audio input/loopback in your operating system, load an authorized instrument in Kontakt, select matching ports and capture. See AUTOSAMPLER.md. No VST host yet.

Release gate: test actual Windows browser, audio routing, MIDI cancellation, loop audition and empty-slot transfer on FM-1 before public distribution. Verify inherited license notices and sample redistribution rights. No third-party sample libraries are bundled. Existing GPL/LGPL notices retained. This is a source beta candidate, not a published release.
