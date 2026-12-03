"""Persistent metadata and exact binary deduplication."""
import json, hashlib, uuid

def migrate(c):
    c.execute('BEGIN IMMEDIATE')
    cols={r[1] for r in c.execute('PRAGMA table_info(instruments)')}
    if 'metadata' not in cols: c.execute("ALTER TABLE instruments ADD COLUMN metadata TEXT NOT NULL DEFAULT '[]'")
    if 'fingerprint' not in cols: c.execute('ALTER TABLE instruments ADD COLUMN fingerprint TEXT')
    for i,h,d in c.execute('SELECT id,hdr,data FROM instruments WHERE fingerprint IS NULL').fetchall():
        c.execute('UPDATE instruments SET fingerprint=? WHERE id=?',(fingerprint(h,d),i))
    c.execute('CREATE INDEX IF NOT EXISTS instrument_fingerprint ON instruments(fingerprint)')

def fingerprint(h,d): return hashlib.sha256(h+d).hexdigest()
def store(c,n,f,h,d,metadata=None):
    records=metadata or []
    if not isinstance(records,list) or any(not isinstance(x,dict) for x in records) or len(json.dumps(records))>65536: raise ValueError('Metadatos inválidos')
    fp=fingerprint(h,d)
    for i,old,h0,d0 in c.execute('SELECT id,metadata,hdr,data FROM instruments WHERE fingerprint=? ORDER BY id',(fp,)):
        if h0!=h or d0!=d: continue
        merged=json.loads(old)
        for x in records:
            if x not in merged: merged.append(x)
        if len(json.dumps(merged))>65536: raise ValueError('Metadatos exceden límite')
        c.execute('UPDATE instruments SET metadata=? WHERE id=?',(json.dumps(merged),i));return i,True
    i=uuid.uuid4().hex
    c.execute('INSERT INTO instruments(id,name,family,hdr,data,metadata,fingerprint) VALUES(?,?,?,?,?,?,?)',(i,n,f,h,d,json.dumps(records),fp));return i,False
