"""Local persistent library; no device writes. SPDX-License-Identifier: GPL-3.0-only"""
import sqlite3, uuid, base64, json, os
from contextlib import closing
from pathlib import Path
from motor import validate
import portable, storage
DB=Path(os.environ.get('C360_LIBRARY',str(Path.home()/'.c360'/'library.sqlite3')))
def run(req):
    DB.parent.mkdir(parents=True,exist_ok=True)
    with closing(sqlite3.connect(DB)) as c, c:
        c.execute('PRAGMA foreign_keys=ON')
        c.execute('CREATE TABLE IF NOT EXISTS instruments(id TEXT PRIMARY KEY,name TEXT,family TEXT,hdr BLOB,data BLOB)')
        c.execute('CREATE TABLE IF NOT EXISTS banks(name TEXT PRIMARY KEY,slots TEXT)')
        storage.migrate(c)
        action=req['action']
        if action=='portable_export':
            raw=portable.pack(c,req['kind'],req.get('selection'),req.get('metadata'))
            return {'file':base64.b64encode(raw).decode()}
        if action=='portable_import':
            return portable.unpack(c,base64.b64decode(req['file'],validate=True))
        if action=='add':
            h,d=(base64.b64decode(req[k],validate=True) for k in ('hdr','bin'));validate.validate(h,d)
            name=str(req.get('name') or h[8:16].decode().strip('\0'))[:100]; ident=uuid.uuid4().hex
            ident,reused=storage.store(c,name,str(req.get('family','Otros'))[:60],h,d,[req['metadata']] if req.get('metadata') else []);return {'id':ident,'reused':reused}
        if action=='list':
            return {'instruments':[dict(id=i,name=n,family=f,bytes=b,zones=z[0]) for i,n,f,b,z in c.execute('SELECT id,name,family,length(data),substr(hdr,7,1) FROM instruments ORDER BY name')], 'banks':[dict(name=n,slots=json.loads(s)) for n,s in c.execute('SELECT name,slots FROM banks ORDER BY name')]}
        if action=='get':
            r=c.execute('SELECT name,hdr,data,metadata FROM instruments WHERE id=?',(req['id'],)).fetchone()
            if not r: raise ValueError('Instrumento inexistente')
            return dict(name=r[0],metadata=json.loads(r[3]),hdr=base64.b64encode(r[1]).decode(),bin=base64.b64encode(r[2]).decode())
        if action=='save_bank':
            slots=req['slots'];name=str(req['name']).strip()[:100]
            if not name or not isinstance(slots,list) or len(slots)!=4: raise ValueError('Banco inválido')
            for i in slots:
                if i is not None and not c.execute('SELECT 1 FROM instruments WHERE id=?',(i,)).fetchone(): raise ValueError('Instrumento inexistente')
            c.execute('INSERT OR REPLACE INTO banks VALUES(?,?)',(name,json.dumps(slots)));return {'ok':True}
        if action=='delete_bank':
            c.execute('DELETE FROM banks WHERE name=?',(req['name'],));return {'ok':True}
        if action=='delete':
            if any(req['id'] in json.loads(s) for s, in c.execute('SELECT slots FROM banks')): raise ValueError('Instrumento asignado a un banco')
            c.execute('DELETE FROM instruments WHERE id=?',(req['id'],));return {'ok':True}
        raise ValueError('Acción desconocida')
