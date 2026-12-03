"""Per-note capture with resumable, atomic mapping and explicit quality checks."""
import argparse, json, math, os, tempfile, time, wave, hashlib
from pathlib import Path
from dataclasses import asdict, replace
import numpy as np
from autosampler import Plan, run
from audio_capture import Capture
from trimming import trim, TrimConfig

def atomic_json(path, obj):
    with tempfile.NamedTemporaryFile(mode='w', dir=path.parent, delete=False, encoding='utf8') as f:
        tmp=Path(f.name); json.dump(obj,f,indent=2)
    try: os.replace(tmp,path)
    finally: tmp.unlink(missing_ok=True)

def pcm16(source, target, min_db=-55, trim_config=None):
    with wave.open(str(source),'rb') as w:
        rate=w.getframerate(); channels=w.getnchannels(); width=w.getsampwidth(); raw=w.readframes(w.getnframes())
    if width!=3 or channels not in (1,2): raise ValueError('Expected PCM24 mono/stereo')
    b=np.frombuffer(raw,dtype=np.uint8).reshape(-1,3).astype(np.int32)
    x=(b[:,0]|b[:,1]<<8|b[:,2]<<16); x=((x^0x800000)-0x800000).reshape(-1,channels)/8388608.
    if not len(x) or np.max(np.abs(x))>=.999: raise ValueError('Empty or clipped capture')
    mono=x.mean(axis=1); rms=float(np.sqrt(np.mean(mono**2)))
    if rms<10**(min_db/20): raise ValueError('Signal too quiet or stereo cancellation')
    report={}
    if trim_config is not None: mono,report=trim(mono,rate,trim_config)
    y=np.clip(np.rint(mono*32768),-32768,32767).astype('<i2')
    with wave.open(str(target),'wb') as w: w.setparams((1,2,rate,0,'NONE','not compressed')); w.writeframes(y.tobytes())
    return dict(frames=len(y),rate=rate,rms=rms,peak=float(np.max(np.abs(mono))),**report)

def digest(path):
    h=hashlib.sha256()
    with open(path,"rb") as f:
        for block in iter(lambda:f.read(65536),b""): h.update(block)
    return h.hexdigest()

def session(folder,plan,capture,*,retries=2,resume=False,settings=None,trim_config=None,progress=lambda:None):
    folder=Path(folder); folder.mkdir(parents=True,exist_ok=True); statepath=folder/'session.json'; mapping=folder/'mapping.json'
    config=dict(plan=asdict(plan),settings=settings or {})
    if trim_config is not None: config["trim"]=asdict(trim_config)
    if statepath.exists():
        if not resume: raise ValueError('Session exists; use --resume')
        state=json.loads(statepath.read_text());
        if state['config']!=config: raise ValueError('Session configuration mismatch')
    else: state=dict(config=config,done={},errors={}); atomic_json(statepath,state)
    mapping.unlink(missing_ok=True)
    for note in plan.notes():
        key=str(note); name=f'n{note:03d}_v{plan.velocity:03d}.wav'; dest=folder/name
        if key in state['done'] and dest.is_file() and state['done'][key].get('sha256')==digest(dest):
            state['errors'].pop(key,None); progress(); continue
        state['done'].pop(key,None)
        for attempt in range(retries+1):
            try:
                with tempfile.TemporaryDirectory(dir=folder) as d:
                    raw=Path(d)/'raw.wav'; out=Path(d)/name
                    capture(replace(plan,low=note,high=note),raw)
                    metrics=pcm16(raw,out,trim_config=trim_config); os.replace(out,dest)
                state['done'][key]=dict(wav=name,root=note,velocity_low=plan.velocity,velocity_high=plan.velocity,sha256=digest(dest),**metrics); state['errors'].pop(key,None); break
            except InterruptedError: raise
            except (ValueError,RuntimeError,OSError) as e: state['errors'][key]=str(e); atomic_json(statepath,state)
        atomic_json(statepath,state)
        if key in state['done']: progress()
    if state['errors'] or len(state['done'])!=len(plan.notes()): raise RuntimeError('Incomplete session; inspect session.json and resume')
    atomic_json(mapping,dict(velocity=plan.velocity,group='AutoSampler',zones=[state['done'][str(n)] for n in plan.notes()])); return mapping

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--folder',required=True); p.add_argument('--port',required=True); p.add_argument('--device',required=True,type=int); p.add_argument('--resume',action='store_true'); p.add_argument('--retries',type=int,default=2); p.add_argument('--rate',type=int,default=44100); p.add_argument('--channels',type=int,default=2)
    for k,v in asdict(Plan()).items(): p.add_argument('--'+k,type=type(v),default=v)
    p.add_argument("--trim",action="store_true"); p.add_argument("--threshold-db",type=float,default=-60); p.add_argument("--pre-ms",type=float,default=40); p.add_argument("--post-ms",type=float,default=80); p.add_argument("--fade-ms",type=float,default=3)
    a=p.parse_args(); plan=Plan(**{k:getattr(a,k) for k in asdict(Plan())});
    if not 0<=a.retries<=5: p.error('retries must be 0..5')
    import sounddevice as sd, mido
    sd.check_input_settings(device=a.device,channels=a.channels,samplerate=a.rate,dtype='float32')
    with mido.open_output(a.port,autoreset=False) as port:
        def capture(one,path):
            cap=Capture(a.rate,a.channels,one.hold+one.release+3)
            try:
                with sd.InputStream(device=a.device,channels=a.channels,samplerate=a.rate,dtype='float32',callback=cap.callback):
                    time.sleep(.15); run(one,lambda kind,**kw:port.send(mido.Message(kind,**kw))); time.sleep(.1)
                cap.save(path)
            finally: cap.close()
        print(session(a.folder,plan,capture,retries=a.retries,resume=a.resume,settings=dict(device=a.device,port=a.port,rate=a.rate,channels=a.channels),trim_config=TrimConfig(threshold_db=a.threshold_db,pre_ms=a.pre_ms,post_ms=a.post_ms,fade_ms=a.fade_ms) if a.trim else None))
if __name__=='__main__': main()
