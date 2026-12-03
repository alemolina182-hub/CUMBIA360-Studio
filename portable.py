"""Portable C360 containers. SPDX-License-Identifier: GPL-3.0-only"""
import io, zipfile, json, hashlib, uuid, base64, re
from motor import validate
import storage
KINDS={'inst','bank','lib'}
LIMIT=1000

def digest(b): return hashlib.sha256(b).hexdigest()
def pack(c,kind,selection=None,metadata=None):
    if kind not in KINDS: raise ValueError('Formato desconocido')
    banks=[]
    if kind=='bank':
        row=c.execute('SELECT name,slots FROM banks WHERE name=?',(selection,)).fetchone()
        if not row: raise ValueError('Banco inexistente')
        banks=[dict(name=row[0],slots=json.loads(row[1]))]
    elif kind=='lib': banks=[dict(name=n,slots=json.loads(s)) for n,s in c.execute('SELECT name,slots FROM banks')]
    ids={selection} if kind=='inst' else {i for b in banks for i in b['slots'] if i is not None} if kind=='bank' else None
    rows=[r for r in c.execute('SELECT id,name,family,hdr,data,metadata FROM instruments') if ids is None or r[0] in ids]
    if ids is not None and ids!={r[0] for r in rows}: raise ValueError('Instrumento inexistente')
    if len(rows)>LIMIT or len(banks)>LIMIT: raise ValueError('Biblioteca demasiado grande')
    m=dict(format='c360'+kind,version=1,firmware='L91',metadata=metadata or {},instruments=[],banks=banks)
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        for i,n,f,h,d,meta in rows:
            validate.validate(h,d)
            m['instruments'].append(dict(id=i,name=n,family=f,metadata=json.loads(meta),hdr_sha256=digest(h),bin_sha256=digest(d)))
            z.writestr(f'instruments/{i}.hdr',h);z.writestr(f'instruments/{i}.bin',d)
        z.writestr('manifest.json',json.dumps(m,ensure_ascii=False).encode())
    return out.getvalue()

def unpack(c,raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos=z.infolist(); names=[x.filename for x in infos]
        if len(names)!=len(set(names)) or len(names)>2*LIMIT+1 or sum(x.file_size for x in infos)>85*1024*1024: raise ValueError('Contenedor excede límites')
        if z.getinfo('manifest.json').file_size>2*1024*1024: raise ValueError('Manifiesto demasiado grande')
        m=json.loads(z.read('manifest.json')); kind=m['format']; items=m['instruments']; banks=m['banks']
        if m['version']!=1 or m['firmware']!='L91' or kind not in {'c360'+k for k in KINDS}: raise ValueError('Versión incompatible')
        if not isinstance(items,list) or not isinstance(banks,list) or len(items)>LIMIT or len(banks)>LIMIT: raise ValueError('Manifiesto inválido')
        if kind=='c360inst' and (len(items)!=1 or banks) or kind=='c360bank' and len(banks)!=1: raise ValueError('Tipo de contenedor inválido')
        mapping={}; expected={'manifest.json'}; pending=[]
        for x in items:
            i=x['id']; n=x['name']; f=x['family']
            if not isinstance(i,str) or not re.fullmatch('[0-9a-f]{32}',i) or i in mapping or not isinstance(n,str) or not isinstance(f,str) or not n or len(n)>100 or len(f)>60: raise ValueError('Instrumento inválido')
            paths=[f'instruments/{i}.{e}' for e in ('hdr','bin')];expected.update(paths)
            if z.getinfo(paths[0]).file_size!=480 or z.getinfo(paths[1]).file_size>81408: raise ValueError('Tamaño de instrumento inválido')
            h,d=map(z.read,paths)
            if digest(h)!=x['hdr_sha256'] or digest(d)!=x['bin_sha256']: raise ValueError('SHA-256 incorrecto')
            validate.validate(h,d)
            records=x.get('metadata',[])
            if not isinstance(records,list): raise ValueError('Metadatos inválidos')
            if m.get('metadata'): records=records+[m['metadata']]
            mapping[i],reused=storage.store(c,n,f,h,d,records);pending.append(reused)
        if set(names)!=expected: raise ValueError('Archivos inesperados')
        newbanks=[]; used={r[0] for r in c.execute('SELECT name FROM banks')}
        for b in banks:
            n=b['name']; slots=b['slots']
            if not isinstance(n,str) or not n.strip() or len(n)>100 or not isinstance(slots,list) or len(slots)!=4 or any(i is not None and i not in mapping for i in slots): raise ValueError('Banco inválido')
            original=n; j=2
            while n in used:
                suffix=f' ({j})';n=original[:100-len(suffix)]+suffix;j+=1
            used.add(n);newbanks.append((n,json.dumps([mapping[i] if i is not None else None for i in slots])))
        c.executemany('INSERT INTO banks VALUES(?,?)',newbanks)
        return dict(instruments=len(pending)-sum(pending),reused=sum(pending),banks=len(newbanks),metadata=m.get('metadata',{}))
