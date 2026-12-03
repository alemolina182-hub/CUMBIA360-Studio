CUMBIA 360 Studio v0.6 — experimental local workbench
Python 3.10+, numpy, scipy, Chrome/Edge. Install: python -m pip install -r requirements.txt
Run: python server.py ; open http://localhost:8765
Windows: iniciar_windows.bat (Python must already be installed).
External NCW RAR needs native libarchive, available on tested Linux. On Windows install a compatible archive.dll with dependencies and set C360_LIBARCHIVE to its full path. Windows not tested.
Import NKI, Analyze, select articulation and velocity for external NCW, attach RAR, convert, preview and export. Embedded WAV mode preserves all zones; velocity/count not verified. Uncheck loop for Banjo. External mode always generates sustain loops. Source samples not included. Use only authorized samples.
USB MIDI inherited experimental v0.5; physical device not tested. Only empty slots, no full backup support. Prefer preview/export before hardware transfer.
Tests: python test_workbench.py DIRECTORY_WITH_ORIGINAL_NKI_AND_RAR. TEST_WORKBENCH.txt records actual backend run. Browser UI not tested. Android and standalone web not supported yet. Local server only; no cloud upload. Large RAR encoded in memory; limit 200 MiB request. Trusted local files only.
Licenses: inherited GPL-3.0 and LGPL-3.0 components; see motor licenses and source attribution.

v0.7: Biblioteca SQLite local (~/.c360/library.sqlite3; C360_LIBRARY permite cambiar ruta). Guarda el instrumento activo convertido o HDR/BIN, filtra por nombre/familia, escucha y crea bancos de cuatro slots. Los bancos son planes locales, no transferencias automáticas. NKB/NKM/SF2/SFZ/Decent Sampler y conversión por lotes pendientes. Respalda el archivo SQLite con el servidor cerrado. No se incluyen sonidos originales.

v0.7.1: SF2 PCM16 mono experimental. Seleccionar .sf2, analizar, elegir preset y convertir. Se admiten rangos globales/locales y loops; no capas simultáneas, estéreo, afinación fina, offsets, grupos exclusivos, SF3 ni reproducción exacta de moduladores, filtros o envolventes. Se extiende el rango a MIDI 0–127. Prueba sintética: python test_sf2.py. No probado con bancos comerciales ni hardware. El límite HTTP de 200 MiB incluye base64. No se incluyen sonidos de terceros.

v0.7.2 — SFZ / Decent Sampler experimental
Seleccione SFZ o DSPRESET y un ZIP con los samples, conservando las rutas relativas al preset. DSLIBRARY debe ser ZIP con DSPRESET y samples internos. Analizar, elegir preset, velocity y cantidad, convertir. WAV y FLAC mono/estéreo (mezcla mono). Requiere soundfile. No admite includes, macros, capas, huecos, round robin, afinación avanzada ni efectos. Los loops explícitos se conservan si caben; si no, se intenta generar uno. No se interpretan loops embebidos automáticamente. SFZ one_shot se aproxima como no-loop. El rango se extiende a MIDI 0–127. Pruebas sintéticas: python test_openformats.py. No validado en Windows, navegador ni hardware.

v0.7.3: experimental NKM reader for unprotected modern HSIN bank structures. NKB uses same candidate reader but is unverified. Select program/group, attach ZIP of WAV/FLAC/NCW samples (unique basenames), convert and save to library. No embedded multi audio, MIDI routing, scripts, original loops or mix reproduction. Sustain required. Test fixture: set C360_NKM_FIXTURE to ConvertWithMoss Kontakt680Template.nkm. Test uses synthetic audio only.

 v0.7.4: Batch UI, sequential conversion of all compatible groups, shared archive, SQLite autosave, JSON report, cooperative cancellation. No persistent queue or deduplication.

v0.7.5: Portable formats. Use the new section to export selected instrument, bank or library and import packages. See PORTABLE_FORMAT.md. Import creates new IDs and renames conflicting banks; no automatic deduplication. Package author/license metadata is not persisted on import. Browser and physical FM-1 testing pending.

V0.7.6 — Integration & Regression
Back up ~/.c360/library.sqlite3 with Studio closed before upgrading. Schema migration is automatic; existing duplicate rows are retained to preserve references. New imports reuse exact HDR+BIN matches; names/families of existing records are retained. Metadata declarations are accumulated, not verified. Windows: Python 3.10+ and Chrome/Edge; RAR requires compatible libarchive DLL (C360_LIBARCHIVE). Windows and physical MIDI not tested. Tests using private fixtures require user-supplied files; no commercial samples included.
