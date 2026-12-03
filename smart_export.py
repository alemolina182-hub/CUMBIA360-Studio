"""Validated direct export from a completed capture session."""
from pathlib import Path
import json,re,base64
from integration import export
PROFILES={'Vientos':(6,'sustain'),'Synth Lead':(6,'auto'),'Percusión':(12,'oneshot'),'Pads':(6,'sustain'),'Otros':(6,'auto')}
def run(session,req):
    session=Path(session).resolve()
    output=req['output']; name=req['name']; family=req.get('family','Otros')
    if not isinstance(output,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,64}',output): raise ValueError('Invalid output')
    if not isinstance(name,str) or not name.strip() or len(name)>100 or family not in PROFILES: raise ValueError('Invalid name/family')
    count,policy=PROFILES[family]; count=req.get('count',count); policy=req.get('policy',policy); velocity=req.get('velocity',100); art=req.get('articulation','normal'); selection=req.get('selection','nearest')
    if type(count)!=int or not 1<=count<=16 or type(velocity)!=int or not 1<=velocity<=127 or policy not in ('auto','oneshot','sustain') or selection not in ('nearest','spectral'): raise ValueError('Invalid export settings')
    if not isinstance(art,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,40}',art): raise ValueError('Invalid articulation')
    root=session/'exports'; out=root/output
    if root.resolve().parent!=session or out.resolve().parent!=root.resolve(): raise ValueError('Invalid export path')
    report=export(session,out,name,art,velocity,count,policy,bool(req.get('save',True)),family,selection)
    return {'report':report,'files':[{'name':f.name,'data':base64.b64encode(f.read_bytes()).decode()} for f in sorted(out.iterdir()) if f.is_file()]}
