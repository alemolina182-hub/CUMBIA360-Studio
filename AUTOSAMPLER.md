# C360 AutoSampler v0.8.1
MIDI generator only; audio capture is not implemented yet. Use a configured MIDI output connected to Kontakt standalone, with the same MIDI channel. A virtual MIDI port may be required on Windows. No automatic device writes.

```
python -m pip install -r requirements-autosampler.txt
python autosampler.py --dry-run
python autosampler.py --list
python autosampler.py --port "EXACT PORT NAME" --low 48 --high 84 --step 6 --velocity 100 --channel 1 --hold 2 --release 0.5
python -m unittest -v test_autosampler
```
Ctrl+C releases the current note when the output remains connected. Test with original or appropriately licensed sounds. Timing uses relative waits and is not sample-accurate. Windows and physical MIDI are not tested.

## v0.8.2 Audio capture
Configure Kontakt output to a virtual audio cable or interface loopback, and select its corresponding input explicitly. This does not automatically expose WASAPI render endpoints. Avoid routing the capture back to its source. Start with low monitoring volume.

```
python -m pip install -r requirements-autosampler.txt
python audio_capture.py --list
python audio_capture.py --device 2 --seconds 5 --out test.wav
python audio_capture.py --device 2 --port "EXACT MIDI PORT" --out session.wav
python -m unittest -v test_audio_capture test_autosampler
```
Replace device index 2 with your actual input. Output is continuous PCM24 WAV plus JSON metrics and approximate MIDI markers, not individual samples yet. Overflow or invalid blocks reject the recording. Capture uses temporary disk storage; limit 600 seconds. Existing output WAV is replaced on successful capture. No automatic gain or normalization. Windows, real MIDI/audio and Kontakt are not tested. Use only sounds licensed for sampling.

## v0.8.3 Automatic Multisampling
Install requirements-autosampler.txt, list MIDI and audio ports with the existing tools, then run:
`python multisampling.py --folder session01 --port "MIDI port" --device 2 --low 48 --high 84 --step 6 --velocity 100`
Use --resume with identical settings to continue an interrupted session. Output is mono PCM16 and mapping.json; session.json records failures. Original PCM24 is temporary, not retained. Silence threshold -55 dBFS RMS; clipping and stereo cancellation are rejected. No automatic trimming yet. Use only sounds licensed for sampling.

## v0.8.4 Silence Detection & Trimming
Enable optional trimming on a new session with `--trim`. Example:
`python multisampling.py --folder session_trim --port "MIDI port" --device 2 --trim --threshold-db -60 --pre-ms 40 --post-ms 80 --fade-ms 3`
Resume requires identical trimming settings. Existing sessions without trimming remain compatible. RMS windows estimate background level; this is not noise removal. Quiet tails may be shortened. Trim metrics are recorded in mapping.json. No normalization is applied. The existing optimizer still has its own onset detection and loop generation. Physical capture and listening tests remain pending.
Run `python -m unittest -v test_trimming test_multisampling test_audio_capture test_autosampler`.

## v0.8.5 Advanced AutoLoop
`python motor/smart.py SESSION OUTPUT --count 6 --policy auto` analyzes periodic stable regions, applies a short overlap and reports PCM and decoded ADPCM seam metrics. `oneshot` disables loops; `sustain` relaxes periodicity threshold but still falls back to one-shot if no reliable match. Existing trim metadata prevents a second onset cut. The equal per-zone budget is retained. Long sounds may be truncated; release is not reconstructed. The legacy SF2 fallback and embedded NKI path retain their previous algorithms. Seam metrics are diagnostic, not an audible quality guarantee. No physical device test.

## v0.8.6 Velocity & Articulation Capture

`python articulation.py --folder Brass --port "MIDI PORT" --device 2 --velocities 40 75 100 127 --trim`

Por defecto captura solo velocity 100 y articulación normal. Para varias articulaciones, añadir `--articulations articulations.example.json` después de adaptar los keyswitches y CC al instrumento. Los valores del ejemplo no son universales. Se envían antes de cada nota; los CC se ponen a cero al terminar (no se restaura su valor previo); los keyswitches son pulsos, no teclas mantenidas. Usar un puerto dedicado. `--resume` exige la misma configuración. Cada capa tiene su propio mapping.json y WAV PCM16 mono. layers.json registra la configuración y finalización. No se verifican hashes de WAV al reanudar.

`python articulation.py --folder Brass --compare normal` compara energía espectral relativa por bandas entre notas equivalentes. No es una evaluación perceptual.

`python articulation.py --folder Brass --select normal --target-velocity 100` devuelve la carpeta de la capa más cercana (empate: menor velocity). Convertir esa carpeta con `python motor/smart.py Brass/normal/v100 export --count 6 --policy sustain` si existe v100. L91 recibe una sola capa; no hay switching dinámico por velocity. El nombre binario heredado sigue siendo TROMPETA. No se ha probado Kontakt/Windows real. Usar solamente fuentes autorizadas.

## v0.8.7 — Smart Sampling Integration
Export an existing completed multilayer session in one command:

    python integration.py capture output --name "Tropical Brass" --articulation normal --velocity 100 --count 6 --policy sustain --save

Output directory must not exist. `--save` adds the validated instrument to the local library and exports C360INST. Without it, only HDR/BIN and report are generated. `--selection spectral` selects the spectral medoid of available velocity layers; default nearest preserves velocity 100. Adaptive allocation redistributes unused sample budgets. Fixed 22050 Hz and global peak gain remain unchanged. Capture itself remains a separate command. Library insertion and filesystem publication are not a single transaction. Use only authorized samples.

## v0.8.8 GUI local
Ejecutar iniciar_windows.bat, abrir http://localhost:8765 y seleccionar Abrir AutoSampler. Configurar un puerto MIDI virtual hacia el instrumento autorizado y una entrada de audio loopback. Buscar dispositivos, definir sesión y notas, iniciar captura. Cargar capas para escuchar WAV y visualizar su onda. Optimizar con nombre de salida nuevo; descargar HDR/BIN y, si se guarda en biblioteca, C360INST. Sesiones en ~/.c360/sessions. Cancelación cooperativa de captura; reanudar con los mismos parámetros. Los niveles se actualizan después de cada grabación, no en tiempo real. El progreso es indeterminado y muestra intentos, no notas completadas. No se cancela la exportación en curso. Sin edición manual de loops ni prueba física Windows/Kontakt.

## v0.8.9 — Integration & Regression
New captures store SHA-256 per WAV. Resume recaptures missing, changed or legacy unhashed WAVs. Export checks hashes when present (legacy maps remain accepted). GUI reports completed notes including resumed notes and polls cumulative peak/RMS during recording. This is not a block-level meter. Windows, physical MIDI/audio and browser rendering remain untested. Manual loop editing and standalone installer remain pending.

Regression: `python -m unittest discover -v` (set C360_NKM_FIXTURE to the Kontakt680Template.nkm fixture for full coverage); `python test_workbench.py /path/to/fixtures`; `node test_batch.mjs`. Private instrument fixtures are not distributed.
