# SPDX-License-Identifier: GPL-3.0-only
import math, wave
from pathlib import Path
import numpy as np
from scipy.signal import resample_poly
import sampleio as s

def resample(x, sr, to=s.SLOT_RATE):
    g=math.gcd(sr,to)
    return resample_poly(np.asarray(x,dtype=float),to//g,sr//g,window=('kaiser',8.6)) if sr!=to else np.asarray(x,dtype=float)

def decode(data,n):
    pred=idx=0; out=[]
    for i in range(n):
        c=(data[i//2]>>(4*(i%2)))&15; step=s.IMA_STEP[idx]
        d=(step>>3)+((step>>2) if c&1 else 0)+((step>>1) if c&2 else 0)+(step if c&4 else 0)
        pred=max(-32768,min(32767,pred-d if c&8 else pred+d)); idx=max(0,min(88,idx+s.IMA_IDX[c&7])); out.append(pred)
    return out

def optimize(pcms, budget=s.SLOT_MAX_DATA):
    # Only remove quiet tails; never truncate audible material to force a fit.
    total=lambda:sum((len(x)+1)//2 for x in pcms)
    if total()<=budget: return pcms
    out=[]
    for x in pcms:
        a=np.asarray(x,dtype=float); peak=max(abs(a)); active=np.flatnonzero(abs(a)>=max(1,peak*0.001))
        end=min(len(a),int(active[-1])+1+441) if len(active) else len(a)
        out.append(x[:end])
    if sum((len(x)+1)//2 for x in out)>budget: raise ValueError('Bank exceeds capacity after quiet-tail optimization; shorten or split bank manually')
    return out

def preview(path,pcm):
    with wave.open(str(path),'wb') as w:
        w.setparams((1,2,s.SLOT_RATE,0,'NONE','')); w.writeframes(np.asarray(pcm,dtype='<i2').tobytes())
