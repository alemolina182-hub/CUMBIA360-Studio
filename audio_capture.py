"""Digital input capture, PCM24 WAV and MIDI event timing (host clock)."""
import argparse, json, math, time, wave, os, tempfile, threading
from pathlib import Path
import numpy as np
from autosampler import Plan, run

class Capture:
    def __init__(self, rate=44100, channels=2, max_seconds=120):
        if rate not in (22050,44100,48000,96000) or channels not in (1,2) or not math.isfinite(max_seconds) or not 0<max_seconds<=600:
            raise ValueError('Invalid capture configuration')
        self.rate=rate; self.channels=channels; self.limit=int(rate*max_seconds)
        self.frames=0; self.peak=0.; self.energy=0.; self.clipped=0; self.errors=[]; self.events=[]; self.lock=threading.Lock()
        self.raw=tempfile.TemporaryFile(); self.start=time.monotonic()
    def callback(self, data, frames, timing, status):
        with self.lock:
            if status: self.errors.append(str(status))
            x=np.asarray(data,dtype=np.float32)
            if x.shape!=(frames,self.channels) or not np.isfinite(x).all(): self.errors.append('Invalid audio block'); return
            if self.frames+frames>self.limit: self.errors.append('Capture limit exceeded'); return
            self.peak=max(self.peak,float(np.max(np.abs(x),initial=0)))
            self.energy+=float(np.sum(x.astype(np.float64)**2)); self.clipped+=int(np.count_nonzero(np.abs(x)>=1))
            q=np.rint(np.clip(x,-1,1)*8388608).clip(-8388608,8388607).astype('<i4')
            self.raw.write(q.view(np.uint8).reshape(-1,4)[:,:3].tobytes()); self.frames+=frames
    def mark(self, kind, **kw):
        with self.lock: self.events.append(dict(kind=kind,seconds=time.monotonic()-self.start,received_frames=self.frames,**kw))
    def report(self):
        return dict(rate=self.rate,channels=self.channels,frames=self.frames,seconds=self.frames/self.rate,peak=self.peak,rms=math.sqrt(self.energy/max(1,self.frames*self.channels)),clipped_values=self.clipped,errors=self.errors,events=self.events)
    def save(self,path):
        if self.errors or not self.frames: raise RuntimeError(f'Invalid capture: {self.errors or "no frames"}')
        path=Path(path); self.raw.seek(0)
        with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as tmp: name=tmp.name
        try:
            with wave.open(name,'wb') as w:
                w.setparams((self.channels,3,self.rate,0,'NONE','not compressed'))
                while block:=self.raw.read(65536*3*self.channels): w.writeframesraw(block)
            os.replace(name,path)
        finally:
            if os.path.exists(name): os.unlink(name)
    def close(self): self.raw.close()

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--list',action='store_true'); p.add_argument('--device',type=int); p.add_argument('--port'); p.add_argument('--out',default='capture.wav'); p.add_argument('--rate',type=int,default=44100); p.add_argument('--channels',type=int,default=2); p.add_argument('--seconds',type=float,default=5); p.add_argument('--pre',type=float,default=.25); p.add_argument('--post',type=float,default=.5)
    for key,typ,default in [('low',int,48),('high',int,84),('step',int,6),('velocity',int,100),('channel',int,1),('hold',float,2),('release',float,.5)]: p.add_argument('--'+key,type=typ,default=default)
    a=p.parse_args(); import sounddevice as sd
    if a.list:
        for i,d in enumerate(sd.query_devices()):
            if d['max_input_channels']: print(i,d['name'],d['max_input_channels'])
        return
    if a.device is None: p.error('Select --device explicitly')
    if not all(math.isfinite(v) and 0<=v<=60 for v in (a.pre,a.post)): p.error('Invalid pre/post')
    plan=Plan(**{k:getattr(a,k) for k in Plan.__dataclass_fields__})
    duration=(len(plan.notes())*(plan.hold+plan.release)+a.pre+a.post) if a.port else a.seconds
    cap=Capture(a.rate,a.channels,duration+2)
    try:
        sd.check_input_settings(device=a.device,channels=a.channels,samplerate=a.rate,dtype='float32')
        with sd.InputStream(device=a.device,channels=a.channels,samplerate=a.rate,dtype='float32',callback=cap.callback):
            cap.start=time.monotonic()
            if a.port:
                import mido
                with mido.open_output(a.port,autoreset=False) as port:
                    def send(kind,**kw):
                        port.send(mido.Message(kind,**kw)); cap.mark(kind,**kw)
                    time.sleep(a.pre); run(plan,send); time.sleep(a.post)
            else: time.sleep(duration)
        cap.save(a.out); report=cap.report(); Path(a.out+'.json').write_text(json.dumps(report,indent=2)); print(json.dumps(report,indent=2))
    finally: cap.close()
if __name__=='__main__': main()
