import unittest,tempfile,struct,zlib,base64
from pathlib import Path
from universal_bank import api
class FullCapacity(unittest.TestCase):
 def test_four_full_banks(self):
  with tempfile.TemporaryDirectory() as t:
   db=Path(t)/'db'; total=0
   for slot in range(1,5):
    kind='drum' if slot%2 else 'melodic'; h=bytearray(480); d=bytes([slot])*81408
    struct.pack_into('<IHBB8sII',h,0,0x504d5346,1,16,0,b'TEST',len(d),zlib.crc32(d))
    for i in range(16):
     lo=36+i if kind=='drum' else i*8; hi=lo if kind=='drum' else lo+7
     struct.pack_into('<5I2h4B',h,32+28*i,i*5088,10176,0,10175,32768,lo*16,0,0,lo,hi,0)
    payload={k:base64.b64encode(v).decode() for k,v in [('hdr',h),('bin',d)]}
    api(dict(action='put',slot=slot,kind=kind,**payload),db)
    got=api(dict(action='get',slot=slot),db);self.assertEqual(got['hdr'],payload['hdr']);self.assertEqual(got['bin'],payload['bin'])
   plan=api({'action':'list'},db);self.assertEqual(plan['bytes'],325632);self.assertEqual(sum(s['zones'] for s in plan['slots']),64)
