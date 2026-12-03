# SPDX-License-Identifier: GPL-3.0-only
"""Optimize decoded, single-articulation Kontakt zones for L91."""
import argparse,json,struct,zlib
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly
import sampleio as s
import autoloop

def feature(x):
    y=x[len(x)//4:len(x)//4+4096]; a=np.abs(np.fft.rfft(y*np.hanning(len(y))))**2
    bands=np.array([a[i:j].sum() for i,j in zip([0,20,60,120,240,480],[20,60,120,240,480,len(a)])]); return np.log1p(100*bands/max(bands.sum(),1e-12))

def select(items,k):
    # Exact contiguous k-medoids, pitch distance plus spectral distance.
    n=len(items); roots=np.array([i[0] for i in items]); f=np.stack([feature(i[1]) for i in items]); cost=abs(roots[:,None]-roots[None,:])+0.35*np.linalg.norm(f[:,None]-f[None,:],axis=2)
    dp=np.full((k+1,n+1),np.inf); dp[0,0]=0; back={}
    for t in range(1,k+1):
        for b in range(t,n+1):
            for a in range(t-1,b):
                c=cost[a:b,a:b].sum(axis=0); j=int(c.argmin()); v=dp[t-1,a]+c[j]
                if v<dp[t,b]: dp[t,b]=v;back[t,b]=(a,a+j)
    out=[]; b=n
    for t in range(k,0,-1): a,j=back[t,b];out.append(items[j]);b=a
    return out[::-1]

def loop(x,budget):
    # Reserve release tail; search for matching waveform and slope in sustained region.
    x=x[:budget].copy(); n=len(x); fade=min(220,n//20); tail=min(1102,n//10); end=n-tail-fade
    if end<1000: raise ValueError('sample too short for sustain')
    starts=np.arange(int(n*.30),int(n*.60)); ref=x[end:end+fade]; windows=np.lib.stride_tricks.sliding_window_view(x,fade)[starts]; err=np.mean((windows-ref)**2,axis=1)/(np.mean(ref**2)+1e-12); j=int(starts[err.argmin()]); a=np.linspace(0,1,fade); x[end:end+fade]=ref*(1-a)+x[j:j+fade]*a
    ls=j+fade; le=end+fade-1; x[-tail:]*=np.linspace(1,0,tail)
    return x,ls,le,float(err.min())

def run(folder,out,k=6,policy="auto",adaptive=False):
    m=json.loads((folder/'mapping.json').read_text()); items=[]
    if not 1<=k<=16: raise ValueError('sample count must be 1..16')
    for z in m['zones']:
        if not z['velocity_low']<=m['velocity']<=z['velocity_high']: raise ValueError('velocity mismatch')
        rate,x=wavfile.read(folder/Path(z['wav']).name);
        if x.dtype != np.int16: raise ValueError('only 16-bit PCM supported')
        x=x.astype(float)/32768; x=x.mean(1) if x.ndim==2 else x
        import math
        g=math.gcd(rate,s.SLOT_RATE);x=resample_poly(x,s.SLOT_RATE//g,rate//g); x=x if "trim_start" in z else x[max(0,s.onset(x.tolist())-110):];items.append((z['root'],x,z))
    items.sort(key=lambda i:i[0]);
    if len({i[0] for i in items})!=len(items): raise ValueError('ambiguous roots; choose a single layer')
    chosen=select(items,min(k,len(items))); budget=2*(s.SLOT_MAX_DATA//len(chosen)); gain=28000/max(1e-9,max(np.max(np.abs(i[1])) for i in chosen)); data=bytearray(); zones=bytearray(); report=[]
    budgets=[budget]*len(chosen)
    if adaptive:
        needs=[(len(i[1])+1)//2 for i in chosen]; left=s.SLOT_MAX_DATA; alloc=[0]*len(needs)
        while left and any(a<n for a,n in zip(alloc,needs)):
            active=[i for i,n in enumerate(needs) if alloc[i]<n]; share=max(1,left//len(active))
            for i in active:
                take=min(share,left,needs[i]-alloc[i]); alloc[i]+=take; left-=take
        budgets=[2*a for a in alloc]
    for ((root,x,z),(lo,hi),budget) in zip(chosen,s.key_split([i[0] for i in chosen]),budgets):
        x,ls,le,mode,metrics=autoloop.optimize(x,budget,policy=policy); pcm=np.clip(x*gain,-32768,32767).astype(np.int16); adp,st=s.ima_encode(pcm.tolist(),ls); zones+=struct.pack('<5I2h4B',len(data),len(pcm),ls,le,32768,root*16,*st,lo,hi,mode);data+=adp;
        decoded=autoloop.decode(adp,len(pcm)); error=float(np.sqrt(np.mean((decoded-pcm.astype(float))**2))); signal=float(np.sqrt(np.mean(pcm.astype(float)**2))); metrics["adpcm_rmse"]=error; metrics["adpcm_snr_db"]=float(20*np.log10(signal/error)) if signal>0 and error>0 else None
        if mode: metrics["adpcm_seam"]=autoloop.seam(decoded,ls,le)
        report.append(dict(root=root,low=lo,high=hi,frames=len(pcm),loop_start=ls,loop_end=le,mode=mode,source=z['wav'],**metrics))
    hdr=(struct.pack('<IHBB8sII8x',0x504D5346,1,len(chosen),0,b'TROMPETA',len(data),zlib.crc32(data))+zones).ljust(480,b'\0');assert len(data)<=s.SLOT_MAX_DATA
    out.mkdir(exist_ok=True,parents=True);(out/'TROMPETA.hdr').write_bytes(hdr);(out/'TROMPETA.bin').write_bytes(data);(out/'report.json').write_text(json.dumps(dict(velocity=m['velocity'],group=m['group'],bytes=len(data),zones=report),indent=2));print(len(data),[i[0] for i in chosen])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('folder',type=Path);p.add_argument('out',type=Path);p.add_argument('--count',type=int,default=6);p.add_argument("--policy",choices=["auto","oneshot","sustain"],default="auto");a=p.parse_args();run(a.folder,a.out,a.count,a.policy)
