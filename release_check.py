"""Validate a portable Windows distribution without confusing source checks with EXE tests."""
import argparse, hashlib, json, os, platform, struct, subprocess
from pathlib import Path

def pe_x64(path):
    with path.open('rb') as f:
        if f.read(2)!=b'MZ': raise ValueError(f'Not PE: {path}')
        f.seek(60); offset=struct.unpack('<I',f.read(4))[0]; f.seek(offset)
        if f.read(4)!=b'PE\0\0' or f.read(2)!=b'd\x86': raise ValueError(f'Not x64 PE: {path}')

def validate(root, execute=False):
    root=Path(root).resolve(); exe=root/'CUMBIA360Studio.exe'; native=root/'_internal/native/c360_native.exe'
    for p in (exe,native): pe_x64(p)
    for name in ('index.html','vst3.html','presets.html','autosampler.html','ui.mjs','motor/extract.py'):
        if not (root/'_internal'/name).is_file(): raise ValueError('Missing resource: '+name)
    report={'architecture':'x64','sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (exe,native)},'runtime':'NOT_RUN'}
    if execute:
        if os.name!='nt': raise RuntimeError('Windows runtime required')
        r=subprocess.run([str(exe),'--self-test'],cwd=root,capture_output=True,text=True,timeout=120,check=True)
        result=json.loads(r.stdout.strip().splitlines()[-1]);
        if result.get('status')!='PASS' or result.get('sdk')!='SDK': raise ValueError('Frozen self-test failed')
        report.update(runtime='PASS',self_test=result)
    return report
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root');p.add_argument('--execute',action='store_true');a=p.parse_args();print(json.dumps(validate(a.root,a.execute),indent=2))
