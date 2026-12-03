"""Offline VST3 multisampling using a frozen preset and isolated renders."""
import hashlib, math, tempfile, wave
from pathlib import Path
import numpy as np
from native_bridge import inspect, invoke, executable
from plugin_state import preset_bytes
from preset_manager import profile
from autosampler import Plan
from articulation import capture_layers
from midi_events import timeline
from multisampling import digest
from trimming import TrimConfig

def capture(folder, req, *, progress=lambda:None, cancelled=lambda:False):
    cfg=profile(req['profile']); plan=Plan(**cfg.pop('plan')); vs=cfg.pop('velocities'); arts=cfg.pop('articulations')
    path,cid=req['path'],req['cid']
    if not any(c['cid']==cid and c['instrument_or_effect'] for c in inspect(path)['classes']): raise ValueError('Invalid plugin class')
    preset=preset_bytes(req,cid)
    if not preset: raise ValueError('Seleccione un preset guardado para congelar el sonido')
    rate,block,bend,mod,trim=(cfg[k] for k in ('rate','block','bend','mod','trim'))
    exe=executable(); path=str(Path(path).resolve())
    settings=dict(source='vst3',path=path,cid=cid,preset_sha256=hashlib.sha256(preset).hexdigest(),engine_sha256=digest(exe),rate=rate,block=block,bend=bend,mod=mod)
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/'state.vstpreset'; f.write_bytes(preset)
        def one(a,p,target):
            if cancelled(): raise InterruptedError()
            events,total=timeline(p,a,rate,bend,mod)
            if total>30*rate: raise ValueError('Render exceeds 30 seconds')
            raw=''.join(' '.join(map(str,e))+'\n' for e in events).encode()
            wav=Path(tmp)/'render.wav'; wav.unlink(missing_ok=True)
            lines=invoke(['--render-plugin',path,cid,str(rate),str(block),str(total),str(wav),str(f)],exe=exe,timeout=60,input_data=raw)
            if len(lines)!=2 or lines[0]!='C360/1\tPLUGIN_AUDIO': raise ValueError('Invalid plugin response')
            peak,rms,channels,mapped,unmapped=lines[1].split('\t'); peak,rms=float(peak),float(rms)
            if not all(math.isfinite(v) and 0<=v<.999 for v in (peak,rms)): raise ValueError('Invalid or clipped render')
            if int(unmapped) and (bend!=8192 or mod or a['cc']): raise ValueError('Plugin has unmapped MIDI controls; expression not guaranteed')
            with wave.open(str(wav),'rb') as w:
                if (w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getnframes())!=(1,2,rate,total): raise ValueError('Invalid WAV')
                x=np.frombuffer(w.readframes(total),dtype='<i2').astype(np.int32)<<8
            b=np.stack([x&255,(x>>8)&255,(x>>16)&255],axis=1).astype(np.uint8)
            with wave.open(str(target),'wb') as w:
                w.setparams((1,3,rate,0,'NONE','not compressed')); w.writeframes(b.tobytes())
            if cancelled(): raise InterruptedError()
        return capture_layers(folder,plan,vs,arts,one,resume=bool(req.get('resume')),settings=settings,trim_config=TrimConfig() if trim else None,progress=progress)
