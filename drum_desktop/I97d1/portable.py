"""Portable projects with embedded original WAVs, no archive path extraction."""
import json, zipfile, hashlib
from dataclasses import asdict
from pathlib import Path
from bank_editor import Bank, Zone

def save_portable(bank,path):
    zones=[]; assets={}
    for z in bank.zones:
        raw=Path(z.path).read_bytes(); digest=hashlib.sha256(raw).hexdigest(); assets[digest]=raw
        zones.append(dict(asdict(z),path=digest,filename=Path(z.path).name))
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as f:
        f.writestr('project.json',json.dumps(dict(version=2,name=bank.name,zones=zones)))
        for digest,raw in assets.items(): f.writestr('audio/'+digest+'.wav',raw)

def load_portable(path,workspace):
    workspace=Path(workspace); workspace.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(path) as f:
        if sum(i.file_size for i in f.infolist())>256*1024*1024: raise ValueError('Project too large')
        d=json.loads(f.read('project.json'))
        if d['version']!=2 or len(d['zones'])>16: raise ValueError('Invalid project')
        zones=[]
        for item in d['zones']:
            z=dict(item); digest=z.pop('path'); name=z.pop('filename')
            if len(digest)!=64 or any(c not in '0123456789abcdef' for c in digest): raise ValueError('Invalid asset ID')
            raw=f.read('audio/'+digest+'.wav')
            if hashlib.sha256(raw).hexdigest()!=digest: raise ValueError('Asset hash mismatch')
            dest=workspace/(digest[:16]+'_'+Path(name.replace('\\','/')).name)
            dest.write_bytes(raw); zones.append(Zone(path=str(dest),**z))
        bank=Bank(d['name'],zones)
        for i in range(len(zones)): bank.render(i)
        return bank
