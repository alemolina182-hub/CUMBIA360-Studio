"""Offline reference multisampling; does not load VST3 plugins."""
import argparse, json, wave, tempfile, math
from pathlib import Path
from dataclasses import asdict
import numpy as np
from autosampler import Plan
from articulation import capture_layers, validate_art
from midi_events import timeline
from native_bridge import invoke, executable
from multisampling import digest
from trimming import TrimConfig
from integration import export

def capture(folder, plan, velocities=(100,), articulations=({'name':'normal'},), *, rate=44100, block=512, bend=8192, mod=0, resume=False, trim=True, progress=lambda:None):
    arts=[validate_art(a) for a in articulations]
    if any(a['keyswitch'] is not None or any(cc not in (1,7) for cc,_ in a['cc']) for a in arts):
        raise ValueError('Reference engine supports CC1/CC7 only; no keyswitch articulations')
    if rate not in (22050,44100,48000,96000) or type(block)!=int or not 1<=block<=8192 or plan.hold+plan.release+.11>30: raise ValueError('Invalid render settings')
    if type(bend)!=int or not 0<=bend<=16383 or type(mod)!=int or not 0<=mod<=127: raise ValueError('Invalid expression')
    exe=executable()
    settings=dict(source='reference_sine',engine_sha256=digest(exe),rate=rate,block=block,bend=bend,mod=mod)
    def one(a,p,target):
        events,total=timeline(p,a,rate,bend,mod)
        raw=''.join(' '.join(map(str,e))+'\n' for e in events).encode()
        with tempfile.TemporaryDirectory() as tmp:
            wav=Path(tmp)/'render.wav'
            lines=invoke(['--render-reference',str(rate),str(block),str(total),str(wav)],exe=exe,input_data=raw)
            if len(lines)!=2 or lines[0]!='C360/1\tREFERENCE_AUDIO': raise ValueError('Invalid native response')
            peak,rms=map(float,lines[1].split('\t'))
            if not all(math.isfinite(v) and 0<=v<.999 for v in (peak,rms)): raise ValueError('Invalid or clipped render')
            with wave.open(str(wav),'rb') as w:
                if (w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getnframes())!=(1,2,rate,total): raise ValueError('Invalid WAV')
                x=np.frombuffer(w.readframes(total),dtype='<i2').astype(np.int32)<<8
            # Lossless widening of PCM16 to the existing capture pipeline's PCM24 input.
            b=np.stack([x&255,(x>>8)&255,(x>>16)&255],axis=1).astype(np.uint8)
            with wave.open(str(target),'wb') as w:
                w.setparams((1,3,rate,0,'NONE','not compressed'));w.writeframes(b.tobytes())
    return capture_layers(folder,plan,velocities,arts,one,resume=resume,settings=settings,trim_config=TrimConfig() if trim else None,progress=progress)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('folder',type=Path);p.add_argument('--velocities',type=int,nargs='+',default=[100]);p.add_argument('--articulations',type=Path);p.add_argument('--resume',action='store_true');p.add_argument('--no-trim',action='store_true');p.add_argument('--rate',type=int,default=44100);p.add_argument('--block',type=int,default=512);p.add_argument('--bend',type=int,default=8192);p.add_argument('--mod',type=int,default=0);p.add_argument('--export',type=Path);p.add_argument('--name',default='C360 Sine');p.add_argument('--layer',default='normal');p.add_argument('--count',type=int,default=6);p.add_argument('--policy',choices=['auto','oneshot','sustain'],default='auto')
    for k,v in asdict(Plan()).items():p.add_argument('--'+k,type=type(v),default=v)
    a=p.parse_args();plan=Plan(**{k:getattr(a,k) for k in asdict(Plan())});arts=json.loads(a.articulations.read_text()) if a.articulations else [{'name':'normal'}]
    print(capture(a.folder,plan,a.velocities,arts,rate=a.rate,block=a.block,bend=a.bend,mod=a.mod,resume=a.resume,trim=not a.no_trim))
    if a.export: print(json.dumps(export(a.folder,a.export,a.name,a.layer,a.velocity,a.count,a.policy),indent=2))
if __name__=='__main__':main()
