
from pathlib import Path
from PyInstaller.utils.hooks import collect_submodules, collect_all

root = Path(SPECPATH)

np_data, np_bins, np_hidden = collect_all('numpy')

data = [
    (str(p), '.')
    for p in root.iterdir()
    if p.suffix in ('.html', '.mjs', '.svg', '.md')
    or p.name == 'LICENSE-GPL-3'
]

data += [(str(root / 'motor/extract.py'), 'motor')]
data += np_data

a = Analysis(
    ['desktop.py'],
    pathex=[str(root), str(root / 'motor')],
    binaries=[
        (str(root / 'native/build-sdk/Release/c360_native.exe'), 'native')
    ] + np_bins,
    datas=data,
    hiddenimports=collect_submodules('mido.backends')
    + np_hidden
    + ['rtmidi', 'sounddevice', 'soundfile'],
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    noarchive=False
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name='CUMBIA360Studio',
    console=True,
    icon='c360.ico'
)

coll = COLLECT(
    exe, a.binaries, a.datas,
    strip=False,
    upx=False,
    name='CUMBIA360Studio'
)
