
from pathlib import Path
from PyInstaller.utils.hooks import collect_submodules, collect_all

root = Path(SPECPATH)

import sys
sys.path.insert(0, str(root))

from packaging_assets import resources, REQUIRED

files = resources(root)
assert set(REQUIRED) <= set(files), 'Missing runtime assets'

data = [(str(root/n), str(Path(n).parent)) for n in files]

np_data, np_bins, np_hidden = collect_all('numpy')
sp_data, sp_bins, sp_hidden = collect_all('scipy')

a = Analysis(
    ['desktop.py'],
    pathex=[str(root), str(root/'motor')],
    binaries=[
        (str(root/'native/build-sdk/Release/c360_native.exe'), 'native')
    ] + np_bins + sp_bins,
    datas=data + np_data + sp_data,
    hiddenimports=collect_submodules('mido.backends') + [
        'rtmidi',
        'sounddevice',
        'soundfile',
        'numpy._core._exceptions'
    ] + np_hidden + sp_hidden,
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    noarchive=False
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='CUMBIA360Studio',
    console=True,
    icon='c360.ico'
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name='CUMBIA360Studio'
)
