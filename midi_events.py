"""Compile an AutoSampler plan into native sample-offset events; no plugin playback."""
from autosampler import Plan
from articulation import validate_art
from native_bridge import invoke

def timeline(plan,art=None,rate=44100,bend=8192,mod=0):
    if rate not in (22050,44100,48000,96000) or type(bend)!=int or not 0<=bend<=16383 or type(mod)!=int or not 0<=mod<=127: raise ValueError('Invalid expression settings')
    a=validate_art(art or {'name':'normal'})
    if a['keyswitch'] in plan.notes(): raise ValueError('Keyswitch overlaps sampled note')
    ch=plan.channel-1; events=[]; t=0
    def emit(kind,key,value): events.append((t,kind,ch,key,value))
    emit(3,0,bend);emit(2,1,mod)
    for cc,val in a['cc']: emit(2,cc,val)
    if a['keyswitch'] is not None:
        emit(0,a['keyswitch'],100);t+=round(.05*rate);emit(1,a['keyswitch'],0)
    t+=round(.1*rate)
    for n in plan.notes():
        emit(0,n,plan.velocity);t+=round(plan.hold*rate);emit(1,n,0);t+=round(plan.release*rate)
    for cc in sorted({1,*[p[0] for p in a['cc']]}):emit(2,cc,0)
    emit(3,0,8192)
    return events,t+1

def preview(req):
    config=req.get('plan',{})
    if not isinstance(config,dict) or set(config)-set(Plan.__dataclass_fields__) or any(type(v)!=int for k,v in config.items() if k not in ('hold','release')) or any(type(v) not in (int,float) for k,v in config.items() if k in ('hold','release')): raise ValueError('Invalid plan')
    plan=Plan(**config);rate=req.get('rate',44100);block=req.get('block',512)
    if type(block)!=int or not 1<=block<=8192:raise ValueError('Invalid block')
    events,total=timeline(plan,req.get('articulation'),rate,req.get('bend',8192),req.get('mod',0))
    raw=''.join(' '.join(map(str,e))+'\n' for e in events).encode()
    lines=invoke(['--events',str(block),str(total)],input_data=raw)
    if lines[0]!='C360/1\tEVENTS' or len(lines)!=len(events)+1:raise ValueError('Invalid event response')
    points=[]
    for line in lines[1:]:
        f,o,k,c,key,n,v=line.split('\t');points.append(dict(frame=int(f),block=int(f)//block,offset=int(o),kind=['note_on','note_off','cc','pitch_bend'][int(k)],channel=int(c)+1,key=int(key),note_id=int(n),normalized=float(v)))
    return dict(events=points,frames=total,rate=rate,block=block,audio_rendered=False)
