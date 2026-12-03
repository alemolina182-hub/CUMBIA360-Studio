"""Native reference synth rendering, explicitly not VST3 playback."""
import base64, tempfile, wave, math
from pathlib import Path
from autosampler import Plan
from midi_events import timeline
from native_bridge import invoke

def render_reference(req):
    note=req.get('note',60);velocity=req.get('velocity',100);rate=req.get('rate',44100);block=req.get('block',512)
    if any(type(v)!=int for v in (note,velocity,rate,block)) or not 1<=block<=8192: raise ValueError('Invalid render settings')
    plan=Plan(low=note,high=note,velocity=velocity,hold=1,release=.25)
    events,total=timeline(plan,rate=rate,bend=req.get('bend',8192),mod=req.get('mod',0))
    raw=''.join(' '.join(map(str,e))+'\n' for e in events).encode()
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'reference.wav';lines=invoke(['--render-reference',str(rate),str(block),str(total),str(p)],input_data=raw)
        if len(lines)!=2 or lines[0]!='C360/1\tREFERENCE_AUDIO':raise ValueError('Invalid render response')
        peak,rms=map(float,lines[1].split('\t'))
        if not all(math.isfinite(v) and 0<=v<=1 for v in (peak,rms)):raise ValueError('Invalid audio metrics')
        with wave.open(str(p),'rb') as w:
            if (w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getnframes())!=(1,2,rate,total):raise ValueError('Invalid WAV')
        return dict(source='reference_sine',plugin_rendered=False,rate=rate,frames=total,peak=peak,rms=rms,wav=base64.b64encode(p.read_bytes()).decode())

def render_plugin(req):
    from native_bridge import inspect
    path=req.get('path');cid=req.get('cid')
    if not any(c['cid']==cid and c['instrument_or_effect'] for c in inspect(path)['classes']): raise ValueError('Invalid plugin class')
    note=req.get('note',60);velocity=req.get('velocity',100);rate=req.get('rate',44100);block=req.get('block',512)
    if any(type(v)!=int for v in (note,velocity,rate,block)) or not 1<=block<=8192: raise ValueError('Invalid render settings')
    plan=Plan(low=note,high=note,velocity=velocity,hold=1,release=.5)
    events,total=timeline(plan,rate=rate,bend=req.get('bend',8192),mod=req.get('mod',0))
    raw=''.join(' '.join(map(str,e))+'\n' for e in events).encode()
    with tempfile.TemporaryDirectory() as tmp:
        from plugin_state import preset_bytes
        preset=preset_bytes(req,cid); args=[]
        if preset:
            f=Path(tmp)/'state.vstpreset';f.write_bytes(preset);args=[str(f)]
        p=Path(tmp)/'plugin.wav';lines=invoke(['--render-plugin',str(Path(path).resolve()),cid,str(rate),str(block),str(total),str(p),*args],timeout=60,input_data=raw)
        if len(lines)!=2 or lines[0]!='C360/1\tPLUGIN_AUDIO':raise ValueError('Invalid plugin response')
        peak,rms,channels,mapped,unmapped=lines[1].split('\t');peak,rms=float(peak),float(rms)
        if not all(math.isfinite(v) and v>=0 for v in (peak,rms)):raise ValueError('Invalid metrics')
        with wave.open(str(p),'rb') as w:
            if (w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getnframes())!=(1,2,rate,total):raise ValueError('Invalid WAV')
        return dict(source='vst3',plugin_rendered=True,rate=rate,frames=total,peak=peak,rms=rms,source_channels=int(channels),mapped=int(mapped),unmapped=int(unmapped),clipped=peak>1,wav=base64.b64encode(p.read_bytes()).decode())
