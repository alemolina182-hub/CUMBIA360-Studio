"""Local AutoSampler jobs; session names are confined to a dedicated directory."""
import os, re, threading, time, json, wave, base64
from pathlib import Path
from autosampler import Plan, run
from articulation import capture_layers, controls
from audio_capture import Capture
from trimming import TrimConfig
from integration import export
ROOT=Path(os.environ.get('C360_SESSIONS',Path.home()/'.c360'/'sessions'))
lock=threading.Lock(); stop=threading.Event(); state={'status':'idle'}
def path(name):
    if not isinstance(name,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,64}',name): raise ValueError('Nombre de sesión inválido')
    p=ROOT/name
    if p.resolve().parent!=ROOT.resolve(): raise ValueError('Ruta inválida')
    return p

def update(**kw):
    with lock: state.update(kw)
def worker(fn):
    try: fn(); update(status='done')
    except InterruptedError: update(status='cancelled')
    except Exception as e: update(status='error',error=str(e))
def launch(fn):
    with lock:
        if state['status']=='running': raise ValueError('Hay una operación activa')
        stop.clear(); state.clear(); state.update(status='running')
        threading.Thread(target=worker,args=(fn,),daemon=True).start()
def capture(req,p):
    import sounddevice as sd, mido
    plan=Plan(**req['plan']); rate=44100; channels=int(req.get('channels',2)); device=int(req['device']); port=req['port']; vs=req['velocities']; arts=req['articulations']
    sd.check_input_settings(device=device,channels=channels,samplerate=rate,dtype='float32')
    total=len(plan.notes())*len(vs)*len(arts); attempts=0; completed=0
    update(completed=0,total=total)
    def progress():
        nonlocal completed
        completed+=1; update(completed=completed)
    def wait(t):
        if stop.wait(t): raise InterruptedError()
    with mido.open_output(port,autoreset=False) as midi:
        def send(kind,**kw): midi.send(mido.Message(kind,**kw))
        def record(art,one,target):
            nonlocal attempts
            if stop.is_set(): raise InterruptedError()
            attempts+=1; update(note=one.low,velocity=one.velocity,articulation=art['name'],attempts=attempts,total=total)
            with controls(art,one,send,wait):
                cap=Capture(rate,channels,one.hold+one.release+3)
                try:
                    def callback(*args): cap.callback(*args)
                    with sd.InputStream(device=device,channels=channels,samplerate=rate,dtype='float32',callback=callback):
                        def monitored_wait(t):
                            deadline=time.monotonic()+t
                            while True:
                                with cap.lock: r=cap.report()
                                update(peak=r['peak'],rms=r['rms'])
                                left=deadline-time.monotonic()
                                if left<=0: break
                                wait(min(.1,left))
                        monitored_wait(.15); run(one,send,monitored_wait); monitored_wait(.1)
                    cap.save(target); update(peak=cap.report()['peak'],rms=cap.report()['rms'])
                finally: cap.close()
        capture_layers(p,plan,vs,arts,record,resume=bool(req.get('resume')),retries=int(req.get('retries',2)),settings=dict(port=port,device=device,rate=rate,channels=channels),trim_config=TrimConfig() if req.get('trim',True) else None,progress=progress)
    update(manifest=True)
def api(req):
    action=req['action']
    if action=='status':
        with lock: return dict(state)
    if action=='cancel': stop.set(); return {'requested':True}
    if action=='devices':
        import sounddevice as sd,mido
        return {'midi':mido.get_output_names(),'audio':[{'id':i,'name':d['name'],'channels':d['max_input_channels']} for i,d in enumerate(sd.query_devices()) if d['max_input_channels']]}
    p=path(req['session'])
    if action=='plugin_capture':
        from plugin_capture import capture as plugin_capture
        from preset_manager import profile
        cfg=profile(req['profile']); total=len(Plan(**cfg['plan']).notes())*len(cfg['velocities'])*len(cfg['articulations'])
        def work():
            completed=0; update(completed=0,total=total)
            def progress():
                nonlocal completed
                completed+=1; update(completed=completed)
                if stop.is_set(): raise InterruptedError()
            plugin_capture(p,req,progress=progress,cancelled=stop.is_set)
        launch(work); return {'started':True}
    if action=='offline_capture':
        from preset_manager import profile
        from offline import capture as offline_capture
        cfg=profile(req['profile']); plan=Plan(**cfg.pop('plan')); vs=cfg.pop('velocities'); arts=cfg.pop('articulations')
        def work():
            completed=0; update(completed=0,total=len(plan.notes())*len(vs)*len(arts))
            def progress():
                nonlocal completed
                completed+=1; update(completed=completed)
                if stop.is_set(): raise InterruptedError()
            offline_capture(p,plan,vs,arts,resume=bool(req.get('resume')),progress=progress,**cfg)
        launch(work); return {'started':True}
    if action=='capture': launch(lambda:capture(req,p)); return {'started':True}
    if action=='smart_export':
        from smart_export import run
        launch(lambda:update(**run(p,req))); return {'started':True}
    if action=='export':
        def work():
            out=p/'exports'/req['output']; report=export(p,out,req['name'],req['articulation'],int(req['velocity']),int(req['count']),req['policy'],bool(req.get('save')),selection=req['selection']); update(report=report,files=[{'name':f.name,'data':base64.b64encode(f.read_bytes()).decode()} for f in out.iterdir() if f.is_file()])
        path(req['output']); launch(work); return {'started':True}
    if action=='layers': return json.loads((p/'layers.json').read_text())
    if action=='sample':
        from articulation import select_layer
        sub=select_layer(p,req['articulation'],int(req['velocity'])); name=req['wav'];
        if not re.fullmatch(r'n\d{3}_v\d{3}\.wav',name): raise ValueError('Sample inválido')
        return {'wav':base64.b64encode((sub/name).read_bytes()).decode()}
    raise ValueError('Acción inválida')
