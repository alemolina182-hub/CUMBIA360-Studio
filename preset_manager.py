"""Local capture profiles and opaque VST3 preset storage; no plugin state execution."""
import contextlib
import os, json, sqlite3, base64, struct, re, uuid
from pathlib import Path
from dataclasses import asdict
from autosampler import Plan
from articulation import validate_art

def profile(raw):
    p=Plan(**raw.get('plan',{}))
    if any(type(getattr(p,k)) is not int for k in ('low','high','step','velocity','channel')): raise ValueError('Invalid MIDI integers')
    vs=raw.get('velocities',[100]); arts=[validate_art(a) for a in raw.get('articulations',[{'name':'normal'}])]
    if not 1<=len(vs)<=16 or any(type(v)!=int or not 1<=v<=127 for v in vs) or len(set(vs))!=len(vs): raise ValueError('Invalid velocities')
    if not 1<=len(arts)<=16 or len({a['name'] for a in arts})!=len(arts): raise ValueError('Invalid articulations')
    opts={k:raw.get(k,v) for k,v in dict(rate=44100,block=512,bend=8192,mod=0,trim=True).items()}
    if any(type(opts[k]) is not int for k in ('rate','block','bend','mod')) or type(opts['trim']) is not bool or opts['rate'] not in (22050,44100,48000,96000) or not 1<=opts['block']<=8192 or not 0<=opts['bend']<=16383 or not 0<=opts['mod']<=127 or p.hold+p.release+.11>30: raise ValueError('Invalid render settings')
    if len(p.notes())*len(vs)*len(arts)>512: raise ValueError('Maximum 512 samples per session')
    return dict(plan=asdict(p),velocities=vs,articulations=arts,**opts)

def preset_info(b):
    if not 48<=len(b)<=16*1024*1024 or b[:4]!=b'VST3': raise ValueError('Invalid VSTPRESET')
    version=struct.unpack_from('<I',b,4)[0]; cid=b[8:40].decode('ascii'); offset=struct.unpack_from('<Q',b,40)[0]
    if version!=1 or not re.fullmatch('[0-9A-Fa-f]{32}',cid) or not 48<=offset<=len(b)-8 or b[offset:offset+4]!=b'List': raise ValueError('Invalid preset header')
    count=struct.unpack_from('<I',b,offset+4)[0]
    if count>128 or offset+8+20*count>len(b): raise ValueError('Invalid chunk table')
    chunks=[]
    for i in range(count):
        tag,start,size=struct.unpack_from('<4sQQ',b,offset+8+20*i)
        if start<48 or start+size>offset: raise ValueError('Invalid chunk bounds')
        chunks.append(tag.decode('ascii'))
    return dict(cid=cid.upper(),version=version,chunks=chunks)

def api(r):
    action=r['action']; path=Path(os.environ.get('C360_PRESETS',Path.home()/'.c360'/'presets.sqlite3'));path.parent.mkdir(parents=True,exist_ok=True)
    with contextlib.closing(sqlite3.connect(path)) as c, c:
        c.execute('CREATE TABLE IF NOT EXISTS items(id TEXT PRIMARY KEY,name TEXT,kind TEXT,meta TEXT,data BLOB,favorite INTEGER DEFAULT 0)')
        if action=='list': return {'items':[dict(id=i,name=n,kind=k,meta=json.loads(m),favorite=bool(f)) for i,n,k,m,f in c.execute('SELECT id,name,kind,meta,favorite FROM items ORDER BY favorite DESC,name')]}
        if action in ('save_profile','import_preset'):
            name=r['name'].strip()
            if not 1<=len(name)<=120: raise ValueError('Invalid name')
            if action=='save_profile': kind='profile';meta=profile(r['profile']);data=None
            else:
                if len(r['data'])>24*1024*1024: raise ValueError('Preset too large')
                data=base64.b64decode(r['data'],validate=True);meta=preset_info(data);kind='vstpreset'
            i=uuid.uuid4().hex;c.execute('INSERT INTO items VALUES(?,?,?,?,?,0)',(i,name,kind,json.dumps(meta),data));return {'id':i}
        i=r['id'];row=c.execute('SELECT kind,data FROM items WHERE id=?',(i,)).fetchone()
        if not row: raise ValueError('Item not found')
        if action=='delete': c.execute('DELETE FROM items WHERE id=?',(i,));return {'ok':True}
        if action=='favorite': c.execute('UPDATE items SET favorite=? WHERE id=?',(int(bool(r['favorite'])),i));return {'ok':True}
        if action=='download' and row[0]=='vstpreset': return {'data':base64.b64encode(row[1]).decode()}
        raise ValueError('Unknown action')
