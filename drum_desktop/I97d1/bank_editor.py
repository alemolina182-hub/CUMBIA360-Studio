# SPDX-License-Identifier: GPL-3.0-only
"""Reusable offline drum bank editor. Markers use 22050 Hz PCM frames."""
from dataclasses import dataclass, asdict
from pathlib import Path
import json, math, zlib, struct
import numpy as np
import sampleio as s
import hq
from c360_import import prepare

@dataclass
class Zone:
    path: str
    start: int = 0
    end: int | None = None
    gain_db: float = 0
    fade_in_ms: float = 0
    fade_out_ms: float = 0

class Bank:
    def __init__(self,name='DRUMS',zones=None):
        self.name=name; self.zones=list(zones or []); self.cache={}
        if len(self.zones)>16: raise ValueError('Maximum 16 zones')
    def add(self,path):
        if len(self.zones)>=16: raise ValueError('Maximum 16 zones')
        p=str(Path(path).resolve()); self.source(p); self.zones.append(Zone(p))
    def source(self,path):
        p=Path(path); st=p.stat(); key=(str(p.resolve()),st.st_mtime_ns,st.st_size)
        if key not in self.cache: self.cache[key]=np.asarray(prepare(p,floating=True)[0],dtype=float)
        return self.cache[key]
    def move(self,a,b):
        if not 0<=a<len(self.zones) or not 0<=b<len(self.zones): raise IndexError('Zone index')
        self.zones.insert(b,self.zones.pop(a))
    def render(self,i):
        z=self.zones[i]; x=self.source(z.path); end=len(x) if z.end is None else z.end
        if not isinstance(z.start,int) or not isinstance(end,int) or not 0<=z.start<end<=len(x): raise ValueError('Invalid markers')
        if not all(math.isfinite(v) for v in (z.gain_db,z.fade_in_ms,z.fade_out_ms)) or not -60<=z.gain_db<=24 or min(z.fade_in_ms,z.fade_out_ms)<0: raise ValueError('Invalid gain/fade')
        y=x[z.start:end].astype(float)*10**(z.gain_db/20)
        for ms,rev in ((z.fade_in_ms,False),(z.fade_out_ms,True)):
            n=min(len(y),round(ms*s.SLOT_RATE/1000))
            if n:
                ramp=np.linspace(0,1,n) if n>1 else np.zeros(1)
                if rev: y[-n:]*=ramp[::-1]
                else: y[:n]*=ramp
        clipped=int(np.count_nonzero((y>32767)|(y< -32768)))
        return np.clip(np.rint(y),-32768,32767).astype(np.int16).tolist(),clipped
    def waveform(self,i,bins=256,edited=False):
        if not 1<=bins<=4096: raise ValueError('Invalid bins')
        x=np.asarray(self.render(i)[0] if edited else self.source(self.zones[i].path))
        return [(int(a.min()),int(a.max())) for a in np.array_split(x,min(bins,len(x)))]
    def budget(self):
        sizes=[(len(self.render(i)[0])+1)//2 for i in range(len(self.zones))]; used=sum(sizes)
        return dict(used=used,capacity=s.SLOT_MAX_DATA,remaining=s.SLOT_MAX_DATA-used,zones=sizes)
    def preview(self,i,path,compressed=False):
        x,_=self.render(i)
        if compressed: x=hq.decode(s.ima_encode(x,0)[0],len(x))
        hq.preview(Path(path),x)
    def export(self,base,optimize=False):
        if not self.zones: raise ValueError('Empty bank')
        rendered=[self.render(i) for i in range(len(self.zones))]; xs=[r[0] for r in rendered]
        if optimize: xs=hq.optimize(xs)
        h,d=s.user_slot(self.name,[(x,36+i,36+i,36+i) for i,x in enumerate(xs)])
        if struct.unpack_from('<I',h,20)[0]!=zlib.crc32(d): raise ValueError('CRC mismatch')
        base=Path(base); report=dict(name=self.name,used=len(d),capacity=s.SLOT_MAX_DATA,zones=[dict(file=Path(z.path).name,frames=len(x),clipped=r[1],removed_tail_frames=len(r[0])-len(x)) for z,x,r in zip(self.zones,xs,rendered)])
        for ext,data in (('.hdr',h),('.bin',d),('.json',json.dumps(report,indent=2).encode())): base.with_suffix(ext).write_bytes(data)
        return report
    def save(self,path):
        p=Path(path); p.write_text(json.dumps(dict(version=1,name=self.name,zones=[asdict(z) for z in self.zones]),indent=2),encoding='utf8')
    @classmethod
    def load(cls,path):
        d=json.loads(Path(path).read_text(encoding='utf8'))
        if d['version']!=1: raise ValueError('Unsupported project version')
        return cls(d['name'],[Zone(**z) for z in d['zones']])
