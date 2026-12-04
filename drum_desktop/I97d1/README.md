# CUMBIA 360 — I9.7b/c
Windows: install Python 3.10+ with Tkinter, then `python -m pip install -r requirements.txt` and `python gui.py`. Playback uses Windows winsound. Add WAV via file picker, select zone, drag markers or enter frames (22050 Hz), apply edits, zoom, reorder with buttons. Save portable .c360bank (ZIP with original WAV and SHA256), reopen or export HDR/BIN/JSON. No device transfer. Original files unchanged. Linux GUI tested under Xvfb; Windows playback not tested. Drag/drop files and graphical fade overlays pending. Existing CLI remains available.

## I9.7d.1
Float64 editing before PCM quantization, undo/redo (100 actions), fade overlays,
optional file drop (`python -m pip install tkinterdnd2`), estimated playback cursor,
and Optimize export. Windows playback uses winsound. Drag/drop and playback
require physical desktop validation. Run `python gui.py`.

Integration API v1: `from integration_api import Session`; use `session.change`
for bank mutations, `session.edit(index, gain_db=-6)` for validated edits,
`undo()`, `redo()`, `describe()` and `audio(index, compressed=True)`.
This is an in-process Python API, not an HTTP or browser API. Portable projects
remain compatible with version 2. No firmware changes.
