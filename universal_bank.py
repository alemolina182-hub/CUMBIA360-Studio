"""Local four-slot plan, independent of legacy library. GPL-3.0-only."""
import base64, hashlib, sqlite3, os
from pathlib import Path
from contextlib import closing
from drum_pipeline import validate_drum
from motor import validate
DB=Path(os.environ.get('C360_UNIVERSAL_DB',str(Path.home()/'.c360'/'universal.sqlite3')))
CAPACITY=81408

def inspect(kind,h,d):
    if kind=='drum': validate_drum(h,d)
    elif kind=='melodic': validate.validate(h,d)
    else: raise ValueError('Unknown bank type')
    return dict(kind=kind,name=h[8:16].decode('ascii',errors='replace').rstrip('\0'),zones=h[6],bytes=len(d),sha256=hashlib.sha256(h+d).hexdigest())

def api(req,db=None):
    db=Path(db or DB); db.parent.mkdir(parents=True,exist_ok=True)
    action=req.get('action')
    with closing(sqlite3.connect(db)) as c,c:
        c.execute('CREATE TABLE IF NOT EXISTS slots(slot INTEGER PRIMARY KEY CHECK(slot BETWEEN 1 AND 4),kind TEXT NOT NULL,hdr BLOB NOT NULL,data BLOB NOT NULL)')
        if action=='list':
            rows={s:inspect(k,h,d) for s,k,h,d in c.execute('SELECT * FROM slots')}
            return {'slots':[dict(slot=s,**rows.get(s,{})) for s in range(1,5)],'bytes':sum(x['bytes'] for x in rows.values()),'capacity':4*CAPACITY}
        s=req.get('slot')
        if type(s)!=int or not 1<=s<=4: raise ValueError('Invalid slot')
        if action=='put':
            if any(not isinstance(req.get(k),str) or len(req[k])>limit for k,limit in [('hdr',640),('bin',108544)]): raise ValueError('Invalid payload size')
            h,d=(base64.b64decode(req[k],validate=True) for k in ('hdr','bin')); kind=req.get('kind'); info=inspect(kind,h,d)
            c.execute('BEGIN IMMEDIATE'); old=c.execute('SELECT hdr,data FROM slots WHERE slot=?',(s,)).fetchone()
            if old and req.get('expected')!=hashlib.sha256(old[0]+old[1]).hexdigest(): raise ValueError('Slot occupied or changed; refresh and confirm')
            if not old and req.get('expected') is not None: raise ValueError('Slot changed; refresh')
            c.execute('INSERT OR REPLACE INTO slots VALUES(?,?,?,?)',(s,kind,h,d));return dict(slot=s,**info)
        row=c.execute('SELECT kind,hdr,data FROM slots WHERE slot=?',(s,)).fetchone()
        if not row: raise ValueError('Empty slot')
        kind,h,d=row; info=inspect(kind,h,d)
        if action=='get': return dict(slot=s,**info,hdr=base64.b64encode(h).decode(),bin=base64.b64encode(d).decode())
        if action=='clear':
            c.execute('BEGIN IMMEDIATE'); current=c.execute('SELECT hdr,data FROM slots WHERE slot=?',(s,)).fetchone()
            if not current or req.get('expected')!=hashlib.sha256(current[0]+current[1]).hexdigest(): raise ValueError('Slot changed; refresh')
            c.execute('DELETE FROM slots WHERE slot=?',(s,));return {'ok':True}
        raise ValueError('Unknown action')
