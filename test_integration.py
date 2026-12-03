import tempfile,sqlite3,base64,zipfile,os
from pathlib import Path
import server,bank
from motor import validate
root=Path(os.environ.get('C360_TEST_FIXTURES','/mnt/data'))
import unittest, os
from unittest.mock import patch
class LegacyFixtureTest(unittest.TestCase):
 def test_roundtrip(self):
  root=Path(os.environ.get('C360_TEST_FIXTURES','/mnt/data'))
  if not all((root/f).is_file() for f in ('C360_test_private.zip','C360_Trompeta_private_v04.zip')): self.skipTest('Private fixtures not supplied')
  with patch.object(bank,'DB',bank.DB):
   with tempfile.TemporaryDirectory() as t:
    bank.DB=Path(t)/'legacy.sqlite'
    with zipfile.ZipFile(root/'C360_test_private.zip') as z:
     p=next(n for n in z.namelist() if n.endswith('.hdr'));h=z.read(p);d=z.read(p[:-4]+'.bin')
    with sqlite3.connect(bank.DB) as c:
     c.execute('CREATE TABLE instruments(id TEXT PRIMARY KEY,name TEXT,family TEXT,hdr BLOB,data BLOB)');c.execute('CREATE TABLE banks(name TEXT PRIMARY KEY,slots TEXT)');c.execute('INSERT INTO instruments VALUES(?,?,?,?,?)',('a'*32,'Legacy','Test',h,d));c.execute('INSERT INTO banks VALUES(?,?)',('Live','["'+ 'a'*32 +'",null,null,null]'))
    req=dict(action='add',hdr=base64.b64encode(h),bin=base64.b64encode(d),metadata={'author':'Test','license':'Test only'})
    r=bank.run(req);assert r['reused'] and r['id']=='a'*32
    assert bank.run(dict(action='get',id=r['id']))['metadata']==[req['metadata']]
    assert bank.run(dict(action='list'))['banks'][0]['slots'][0]==r['id']
    raw=bank.run(dict(action='portable_export',kind='lib'))['file'];bank.DB=Path(t)/'new.sqlite';bank.run(dict(action='portable_import',file=raw));i=bank.run(dict(action='list'))['instruments'][0]['id'];assert bank.run(dict(action='get',id=i))['metadata']==[req['metadata']]
    try:validate.validate(h,bytes([d[0]^1])+d[1:]);raise RuntimeError('CRC accepted')
    except ValueError:pass
    print('PASS legacy migration, exact dedup, metadata roundtrip, bank preservation, CRC')
