"""Capture independent velocity/articulation layers; select one for L91."""
import argparse, json, re, time, math
from pathlib import Path
from dataclasses import replace, asdict
from contextlib import contextmanager
import numpy as np
from autosampler import Plan, run
from multisampling import session, atomic_json
from trimming import TrimConfig


def validate_art(a):
    if not isinstance(a,dict) or set(a)-{'name','cc','keyswitch'}: raise ValueError('Invalid articulation')
    name=a.get('name','')
    if not isinstance(name,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,40}',name): raise ValueError('Invalid articulation name')
    cc=a.get('cc',[]); ks=a.get('keyswitch')
    if not isinstance(cc,list) or any(not isinstance(p,list) or len(p)!=2 or any(type(x)!=int or not 0<=x<=127 for x in p) or p[0]>=120 for p in cc): raise ValueError('Invalid CC')
    if len({p[0] for p in cc})!=len(cc): raise ValueError('Duplicate CC')
    if ks is not None and (type(ks)!=int or not 0<=ks<=127): raise ValueError('Invalid keyswitch')
    return dict(name=name,cc=cc,keyswitch=ks)

@contextmanager
def controls(a,plan,send,wait=time.sleep):
    ch=plan.channel-1; ks=a['keyswitch']; applied=[]
    try:
        for cc,val in a['cc']:
            applied.append(cc); send('control_change',channel=ch,control=cc,value=val)
        if ks is not None:
            try:
                send('note_on',channel=ch,note=ks,velocity=100); wait(.05)
            finally: send('note_off',channel=ch,note=ks,velocity=0)
        wait(.1); yield
    finally:
        for cc in applied: send('control_change',channel=ch,control=cc,value=0)


def capture_layers(folder,plan,velocities,articulations,capture,*,resume=False,retries=2,settings=None,trim_config=None,progress=lambda:None):
    folder=Path(folder); vs=list(velocities); arts=[validate_art(a) for a in articulations]
    if not vs or len(vs)>16 or len(set(vs))!=len(vs) or any(type(v)!=int or not 1<=v<=127 for v in vs): raise ValueError('Invalid velocities')
    if not arts or len(arts)>16 or len({a['name'].lower() for a in arts})!=len(arts): raise ValueError('Invalid articulations')
    if any(a['keyswitch'] in plan.notes() for a in arts): raise ValueError('Keyswitch overlaps sampled note')
    if not 0<=retries<=5: raise ValueError('Invalid retries')
    folder.mkdir(parents=True,exist_ok=True); manifest=folder/'layers.json'; config=dict(plan=asdict(plan),velocities=vs,articulations=arts,settings=settings or {},trim=asdict(trim_config) if trim_config else None)
    if manifest.exists():
        if not resume or json.loads(manifest.read_text())['config']!=config: raise ValueError('Existing session or configuration mismatch')
    elif resume: raise ValueError('No session to resume')
    state=dict(version=1,config=config,layers=[],complete=False); atomic_json(manifest,state)
    for a in arts:
        for v in vs:
            sub=folder/a['name']/f'v{v:03d}'; p=replace(plan,velocity=v)
            m=session(sub,p,lambda one,path:capture(a,one,path),resume=resume and (sub/'session.json').exists(),retries=retries,settings=dict(articulation=a,**(settings or {})),trim_config=trim_config,progress=progress)
            state['layers'].append(dict(articulation=a['name'],velocity=v,mapping=m.relative_to(folder).as_posix())); atomic_json(manifest,state)
    state['complete']=True; atomic_json(manifest,state); return manifest


def select_layer(folder,articulation,velocity=100):
    folder=Path(folder); m=json.loads((folder/'layers.json').read_text())
    if not m['complete']: raise ValueError('Incomplete capture')
    options=[x for x in m['layers'] if x['articulation']==articulation]
    if not options: raise ValueError('Unknown articulation')
    x=min(options,key=lambda x:(abs(x['velocity']-velocity),x['velocity']))
    return folder/articulation/f"v{x['velocity']:03d}"


def compare(folder,articulation):
    import wave
    folder=Path(folder); m=json.loads((folder/'layers.json').read_text()); rows=[]
    for layer in m['layers']:
        if layer['articulation']!=articulation: continue
        sub=select_layer(folder,articulation,layer['velocity']); zones=json.loads((sub/'mapping.json').read_text())['zones']; features={}
        for z in zones:
            with wave.open(str(sub/z['wav'])) as w:
                rate=w.getframerate(); x=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float)/32768
            spec=np.abs(np.fft.rfft(x*np.hanning(len(x))))**2; f=np.fft.rfftfreq(len(x),1/rate); bands=np.array([spec[(f>=lo)&(f<hi)].sum() for lo,hi in zip([0,250,500,1000,2000,4000],[250,500,1000,2000,4000,float('inf')])]); features[z['root']]=bands/max(bands.sum(),1e-20)
        rows.append((layer['velocity'],features))
    if not rows: raise ValueError('Unknown articulation')
    return [{'a':a,'b':b,'mean_spectral_distance':float(np.mean([np.linalg.norm(x[n]-y[n]) for n in sorted(x.keys()&y.keys())]))} for i,(a,x) in enumerate(rows) for b,y in rows[i+1:] if x.keys()&y.keys()]


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--folder',required=True); p.add_argument('--port'); p.add_argument('--device',type=int); p.add_argument('--velocities',type=int,nargs='+',default=[100]); p.add_argument('--articulations',type=Path); p.add_argument('--resume',action='store_true'); p.add_argument('--trim',action='store_true'); p.add_argument('--retries',type=int,default=2); p.add_argument('--rate',type=int,default=44100); p.add_argument('--channels',type=int,choices=[1,2],default=2); p.add_argument('--select'); p.add_argument('--compare'); p.add_argument('--target-velocity',type=int,default=100)
    for k,v in asdict(Plan()).items(): p.add_argument('--'+k,type=type(v),default=v)
    a=p.parse_args()
    if a.select: print(select_layer(a.folder,a.select,a.target_velocity)); return
    if a.compare: print(json.dumps(compare(a.folder,a.compare),indent=2)); return
    if a.port is None or a.device is None: p.error('--port and --device required for capture')
    import sounddevice as sd, mido
    from audio_capture import Capture
    plan=Plan(**{k:getattr(a,k) for k in asdict(Plan())}); arts=json.loads(a.articulations.read_text()) if a.articulations else [{'name':'normal'}]
    sd.check_input_settings(device=a.device,channels=a.channels,samplerate=a.rate,dtype='float32')
    with mido.open_output(a.port,autoreset=False) as port:
        def send(kind,**kw): port.send(mido.Message(kind,**kw))
        def capture(art,one,path):
            with controls(art,one,send):
                cap=Capture(a.rate,a.channels,one.hold+one.release+3)
                try:
                    with sd.InputStream(device=a.device,channels=a.channels,samplerate=a.rate,dtype='float32',callback=cap.callback):
                        time.sleep(.15); run(one,send); time.sleep(.1)
                    cap.save(path)
                finally: cap.close()
        print(capture_layers(a.folder,plan,a.velocities,arts,capture,resume=a.resume,retries=a.retries,settings=dict(port=a.port,device=a.device,rate=a.rate,channels=a.channels),trim_config=TrimConfig() if a.trim else None))
if __name__=='__main__': main()
