import unittest,tempfile,base64,struct,zlib
from pathlib import Path
import server
from universal_bank import api

def pair(kind='drum',size=81408):
 h=bytearray(480);d=bytes(size);struct.pack_into('<IHBB8sII',h,0,0x504d5346,1,1,0,b'TEST',size,zlib.crc32(d));struct.pack_into('<5I2h4B',h,32,0,size*2,0,size*2-1,32768,576,0,0,36 if kind=='drum' else 0,36 if kind=='drum' else 127,0);return {k:base64.b64encode(v).decode() for k,v in [('hdr',h),('bin',d)]}
class Universal(unittest.TestCase):
 def test_capacity_and_persistence(self):
  with tempfile.TemporaryDirectory() as t:
   db=Path(t)/'db'; call=lambda **q:api(q,db)
   for s in range(1,5):
    k='drum' if s%2 else 'melodic';call(action='put',slot=s,kind=k,**pair(k))
   self.assertEqual(call(action='list')['bytes'],325632)
   for s in range(1,5):
    k='drum' if s%2 else 'melodic';self.assertEqual(call(action='get',slot=s)['bin'],pair(k)['bin'])
   old=call(action='get',slot=1)
   with self.assertRaises(ValueError):call(action='put',slot=1,kind='drum',**pair())
   with self.assertRaises(ValueError):call(action='clear',slot=1,expected='bad')
   call(action='put',slot=1,kind='drum',expected=old['sha256'],**pair(size=100))
   with self.assertRaises(ValueError):call(action='clear',slot=1,expected=old['sha256'])
   call(action='clear',slot=1,expected=call(action='get',slot=1)['sha256']);self.assertEqual(call(action='list')['bytes'],244224)
 def test_invalid(self):
  with tempfile.TemporaryDirectory() as t:
   db=Path(t)/'db'
   for s,k,p in [(0,'drum',pair()),(5,'drum',pair()),(1,'melodic',pair()),(1,'drum',pair('melodic')),(1,'drum',pair(size=81409)),(1,'drum',dict(pair(),bin='AAAA'))]:
    with self.assertRaises(ValueError):api(dict(action='put',slot=s,kind=k,**p),db)
   self.assertEqual(api({'action':'list'},db)['bytes'],0)
if __name__=='__main__':unittest.main()
