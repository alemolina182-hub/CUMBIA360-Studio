"""Conservative RMS trimming; no gain normalization or noise subtraction."""
from dataclasses import dataclass, asdict
import numpy as np

@dataclass(frozen=True)
class TrimConfig:
    threshold_db: float = -60
    noise_margin_db: float = 10
    pre_ms: float = 40
    post_ms: float = 80
    fade_ms: float = 3

def trim(x, rate, config=TrimConfig()):
    x=np.asarray(x,dtype=float)
    if x.ndim!=1 or not len(x) or not np.isfinite(x).all() or rate<=0: raise ValueError('Invalid mono audio')
    if not -100<=config.threshold_db<=-20 or not 0<=config.noise_margin_db<=30 or any(not 0<=v<=1000 for v in (config.pre_ms,config.post_ms,config.fade_ms)): raise ValueError('Invalid trim configuration')
    win=max(1,round(rate*.01)); hop=max(1,win//2)
    starts=np.arange(0,len(x),hop); ends=np.minimum(starts+win,len(x)); cs=np.r_[0,np.cumsum(x*x)]
    rms=np.sqrt(np.maximum(0,(cs[ends]-cs[starts])/(ends-starts)))
    peak=float(rms.max()); floor=float(np.percentile(rms,10)); base=10**(config.threshold_db/20)
    if peak<base: raise ValueError('No audible signal')
    # Do not mistake a continuous sustained note for noise.
    threshold=max(base,min(floor*10**(config.noise_margin_db/20),peak*.05))
    active=np.flatnonzero(rms>=threshold)
    if not len(active): raise ValueError('No active audio')
    a=max(0,int(starts[active[0]])-round(rate*config.pre_ms/1000)); b=min(len(x),int(ends[active[-1]])+round(rate*config.post_ms/1000))
    y=x[a:b].copy(); fade=min(round(rate*config.fade_ms/1000),len(y)//2)
    # Fade only newly cut boundaries, not original attacks.
    if fade>1:
        if a>0:y[:fade]*=np.linspace(0,1,fade)
        if b<len(x):y[-fade:]*=np.linspace(1,0,fade)
    return y,dict(original_frames=len(x),trim_start=a,trim_end=b,removed_frames=len(x)-len(y),noise_rms=floor,threshold_rms=threshold,config=asdict(config))
