# I9.7d.2b Mobile Web
Run python -m http.server 8000 and open http://localhost:8000. HTTPS hosting required for remote mobile access and Web Crypto. Import WAV, edit, preview, save/open .c360bank and export ZIP. Run node test.mjs and node test_full.mjs. Browser audio and touch not validated. No firmware changes. Undo/redo and drag markers pending.

## I9.7d.2c
Undo/redo (100 snapshots), pointer marker editing on release, invalid zone checks, WAV rate 8–384 kHz and 30-second per-file duration limit. Node regression passes. Chromium launched but navigation was blocked by administrator policy; browser test is supplied for local execution. No physical Android or audio playback validation. History retains references to audio buffers; memory profiling pending. Run node test_hardening.mjs and python test_browser.py (Playwright + Chromium; adjust executable path on Windows).

## I9.7d.2d
Zoom horizontal/vertical y desplazamiento, caché de cuatro vistas por buffer, cursor basado en AudioContext y A/B con posición aproximada (no gapless). Historial limitado a 100 acciones y 64 MiB de buffers referenciados por historial; no es límite global de memoria. PWA con manifest y service worker: servir por HTTPS o localhost; abrir index.html antes de desconectar. Guardar proyectos manualmente. Ejecutar node test_performance.mjs y suites anteriores. Validación real de navegador/Android y offline pendiente. No modifica firmware.
