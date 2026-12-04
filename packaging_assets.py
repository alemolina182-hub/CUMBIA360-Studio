"""Single resource contract for frozen build and validation."""
from pathlib import Path
ROOT=Path(__file__).resolve().parent
DRUM=('index.html','core.mjs','worker.mjs','portable.mjs','sw.js','manifest.webmanifest','icon192.png','icon512.png','LICENSE','studio.css')
def resources(root=ROOT):
    return tuple(sorted([p.name for p in root.iterdir() if p.is_file() and (p.suffix in ('.html','.mjs','.svg','.md','.css') or p.name=='LICENSE-GPL-3') and not p.name.startswith('test')]+['motor/extract.py','motor/LICENSE-GPL-3','motor/LICENSE-LGPL-3']+['drum_web/'+n for n in DRUM]))
# Explicit runtime minimum, independent of source tree enumeration.
REQUIRED=('index.html','editor.html','editor.mjs','editor_ui.mjs','universal.html','universal.mjs','device_transfer.mjs','engine.mjs','vst3.html','vst3.mjs','presets.html','presets.mjs','autosampler.html','autosampler_gui.mjs','ui.mjs','batch.mjs','preferences.mjs','studio.css','motor/extract.py','motor/LICENSE-GPL-3','motor/LICENSE-LGPL-3')+tuple('drum_web/'+n for n in DRUM)
