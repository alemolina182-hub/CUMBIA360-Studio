# SPDX-License-Identifier: GPL-3.0-only
"""Conservative periodic sustain detection and budgeted loop construction."""
import numpy as np
from scipy.signal import correlate, find_peaks
import sampleio as s

def decode(data,n):
    p=j=0; out=np.empty(n)
    for t in range(n):
        c=(data[t//2]>>(4*(t%2)))&15; step=s.IMA_STEP[j]
        d=(step>>3)+sum(step>>shift for bit,shift in ((4,0),(2,1),(1,2)) if c&bit)
        p=max(-32768,min(32767,p+(-d if c&8 else d))); j=max(0,min(88,j+s.IMA_IDX[c&7]));out[t]=p
    return out

def seam(x,a,b):
    scale=max(float(np.sqrt(np.mean(x[a:b+1]**2))),1e-9)
    return float((abs(x[b]-x[a])+abs((x[b]-x[b-1])-(x[a+1]-x[a])))/scale)

def optimize(x,budget,rate=22050,policy='auto'):
    x=np.asarray(x,dtype=float)
    if x.ndim!=1 or not len(x) or not np.isfinite(x).all() or budget<2 or rate<1000 or policy not in ('auto','oneshot','sustain'):raise ValueError('Invalid loop input')
    budget=int(budget); n=min(len(x),budget)
    def fallback(reason):
        y=x[:n].copy(); f=min(len(y),max(2,int(rate*.005))); y[-f:]*=np.linspace(1,0,f)
        return y,0,len(y)-1,0,dict(reason=reason,truncated=len(x)>n)
    if policy=='oneshot':return fallback('requested oneshot')
    # Analyze only the available prefix; reserve space for attack and tail.
    y=x[:n].copy(); w=max(16,int(rate*.025)); start=max(w,int(rate*.08)); stop=n-max(w,int(rate*.05));
    if stop-start<4*w:return fallback('insufficient sustain')
    blocks=np.array([np.sqrt(np.mean(y[i:i+w]**2)) for i in range(start,stop-w+1,w)])
    peak=max(np.max(np.abs(y)),1e-9); candidates=[]
    for i in range(len(blocks)-3):
        r=blocks[i:i+4]
        if min(r)<peak*.035 or min(r)/max(r)<.72:continue
        a=start+i*w; seg=y[a:a+4*w]; seg=seg-seg.mean(); ac=correlate(seg,seg,mode='full',method='fft')[len(seg)-1:]; ac/=max(ac[0],1e-12)
        lmin=max(2,int(rate/1800)); lmax=min(len(ac)//3,int(rate/45)); peaks=find_peaks(ac[lmin:lmax+1])[0]+lmin
        if not len(peaks):continue
        lag=int(peaks[np.argmax(ac[peaks])]); quality=float(ac[lag]);
        if quality<(.65 if policy=='sustain' else .78):continue
        # Several periods, with a short overlap at the end, all within stable region.
        fade=min(lag,max(4,int(rate*.008))); length=(3*w//lag)*lag
        if length<2*lag or a+length+fade>=stop:continue
        b=a+length; ref=y[a:a+fade]; end=y[b:b+fade]; err=float(np.mean((ref-end)**2)/max(np.mean(ref**2),1e-12)); candidates.append((err+1-quality,a,b,fade,lag,quality,err))
    if not candidates:return fallback('no reliable periodic sustain')
    _,a,b,f,lag,q,err=min(candidates)
    if err>.5:return fallback('poor waveform match')
    alpha=np.linspace(0,1,f); y[b:b+f]=y[b:b+f]*(1-alpha)+y[a:a+f]*alpha
    ls=a+f; le=b+f-1
    # Preserve actual ending where possible, otherwise taper the budgeted prefix.
    tail=min(n-le-1,max(2,int(rate*.015)))
    if tail>1:y[-tail:]*=np.linspace(1,0,tail)
    return y,ls,le,2,dict(reason='periodic sustain',period_frames=lag,correlation=q,match_error=err,pcm_seam=seam(y,ls,le),truncated=len(x)>n)
