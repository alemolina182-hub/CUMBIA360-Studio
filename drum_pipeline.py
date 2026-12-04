"""Read-only capture bridge and one-shot bank validation. GPL-3.0-only."""
import base64, hashlib, json, re, struct, zlib
from pathlib import Path
MAX_RAW=32*1024*1024

def validate_drum(h,d):
    if len(h)!=480: raise ValueError('Invalid header length')
    magic,v,n,flags,name,size,crc=struct.unpack_from('<IHBB8sII',h)
    if magic!=0x504d5346 or v!=1 or flags or not 1<=n<=16 or size!=len(d) or size>81408 or crc!=zlib.crc32(d): raise ValueError('Invalid drum header/CRC')
    pos=0
    for i in range(n):
        off,frames,ls,le,rate,root,pred,idx,lo,hi,mode=struct.unpack_from('<5I2h4B',h,32+28*i)
        if not (off==pos and frames>0 and ls==0 and le==frames-1 and rate==32768 and root==(36+i)*16 and pred==idx==mode==0 and lo==hi==36+i): raise ValueError('Invalid one-shot zone')
        pos+=(frames+1)//2
        if pos>size: raise ValueError('Invalid zone bounds')
    if pos!=size: raise ValueError('Invalid data length')
    return {'zones':n,'bytes':size,'capacity':81408,'kind':'drum'}

def capture_files(req,root):
    session=req.get('session'); art=req.get('articulation'); velocity=req.get('velocity')
    if not isinstance(session,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,64}',session) or not isinstance(art,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,64}',art) or type(velocity)!=int or not 1<=velocity<=127: raise ValueError('Invalid capture selection')
    root=Path(root).resolve(); folder=(root/session).resolve()
    if folder.parent!=root: raise ValueError('Invalid session path')
    manifest=json.loads((folder/'layers.json').read_text())
    if not manifest.get('complete'): raise ValueError('Incomplete capture')
    layers=[x for x in manifest['layers'] if x['articulation']==art]
    if not layers: raise ValueError('Unknown articulation')
    layer=min(layers,key=lambda x:(abs(x['velocity']-velocity),x['velocity']))
    sub=(folder/art/f"v{layer['velocity']:03d}").resolve()
    if not sub.is_relative_to(folder): raise ValueError('Invalid layer path')
    mapping=json.loads((sub/'mapping.json').read_text()); zones=mapping['zones']
    if req['action']=='list': return {'velocity':layer['velocity'],'zones':[{'index':i,'root':z['root'],'filename':z['wav']} for i,z in enumerate(zones)]}
    ids=req.get('indices')
    if not isinstance(ids,list) or not 1<=len(ids)<=16 or any(type(i)!=int or not 0<=i<len(zones) for i in ids) or len(set(ids))!=len(ids): raise ValueError('Select 1–16 distinct zones')
    files=[]; total=0
    for i in ids:
        z=zones[i]; name=z['wav']; p=(sub/name).resolve()
        if Path(name).name!=name or p.parent!=sub or p.suffix.lower()!='.wav': raise ValueError('Invalid WAV path')
        total+=p.stat().st_size
        if total>MAX_RAW: raise ValueError('Capture selection exceeds 32 MiB')
        raw=p.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=z.get('sha256'): raise ValueError('Sample SHA256 mismatch')
        files.append({'filename':name,'raw':base64.b64encode(raw).decode()})
    return {'files':files,'velocity':layer['velocity']}

def api(req):
    if req.get('action')=='validate': return validate_drum(*(base64.b64decode(req[k],validate=True) for k in ('hdr','bin')))
    if req.get('action') not in ('list','fetch'): raise ValueError('Unknown action')
    from gui_api import ROOT,lock,state
    with lock:
        if state['status']=='running': raise ValueError('Capture running')
        return capture_files(req,ROOT)
