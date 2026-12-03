"""C360 v0.8.1: MIDI note scheduling, with injectable clock and output."""
import argparse, time, json
from dataclasses import dataclass

@dataclass(frozen=True)
class Plan:
    low:int=48
    high:int=84
    step:int=6
    velocity:int=100
    channel:int=1
    hold:float=2.0
    release:float=0.5
    def __post_init__(self):
        import math
        if not (0<=self.low<=self.high<=127 and 1<=self.step<=127 and 1<=self.velocity<=127 and 1<=self.channel<=16 and math.isfinite(self.hold) and math.isfinite(self.release) and 0.05<=self.hold<=60 and 0<=self.release<=60):
            raise ValueError('Parámetros MIDI inválidos')
    def notes(self):
        notes=list(range(self.low,self.high+1,self.step))
        if notes[-1]!=self.high: notes.append(self.high)
        return notes

def run(plan,send,wait=time.sleep,progress=lambda x:None):
    ch=plan.channel-1
    for i,n in enumerate(plan.notes()):
        progress({'note':n,'index':i+1,'total':len(plan.notes())})
        try:
            send('note_on',channel=ch,note=n,velocity=plan.velocity)
            wait(plan.hold)
        finally:
            send('note_off',channel=ch,note=n,velocity=0)
        wait(plan.release)

def main():
    p=argparse.ArgumentParser(description='C360 MIDI Note Generator')
    p.add_argument('--list',action='store_true');p.add_argument('--port');p.add_argument('--dry-run',action='store_true')
    for key,typ,default in [('low',int,48),('high',int,84),('step',int,6),('velocity',int,100),('channel',int,1),('hold',float,2),('release',float,.5)]:p.add_argument('--'+key,type=typ,default=default)
    a=p.parse_args();plan=Plan(**{k:getattr(a,k) for k in Plan.__dataclass_fields__})
    if a.dry_run:
        print(json.dumps({'notes':plan.notes(),'seconds':len(plan.notes())*(plan.hold+plan.release),'velocity':plan.velocity}));return
    import mido
    if a.list:
        print('\n'.join(mido.get_output_names()));return
    if not a.port:p.error('Indica --port o --list')
    with mido.open_output(a.port,autoreset=False) as port:
        run(plan,lambda kind,**kw:port.send(mido.Message(kind,**kw)),progress=lambda x:print(x,flush=True))
if __name__=='__main__':main()
