from pathlib import Path
from PyInstaller.utils.hooks import collect_submodules
root=Path(SPECPATH)
import sys
sys.path.insert(0,str(root))
from packaging_assets import resources, REQUIRED
# Root assets include '.css'; nested assets retain their 'drum_web' directory, including worker.mjs.
files=resources(root)
assert set(REQUIRED)<=set(files), 'Missing runtime assets'
data=[(str(root/n),str(Path(n).parent)) for n in files]
a=Analysis(['desktop.py'],pathex=[str(root),str(root/'motor')],binaries=[(str(root/'native/build-sdk/Release/c360_native.exe'),'native')],datas=data,hiddenimports=collect_submodules('mido.backends')+['rtmidi','sounddevice','soundfile'],hookspath=[],runtime_hooks=[],excludes=[],noarchive=False)
pyz=PYZ(a.pure)
exe=EXE(pyz,a.scripts,[],exclude_binaries=True,name='CUMBIA360Studio',console=True,icon='c360.ico')
coll=COLLECT(exe,a.binaries,a.datas,strip=False,upx=False,name='CUMBIA360Studio')
