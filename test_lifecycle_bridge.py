import unittest
from unittest.mock import patch
import native_bridge as b
class ProbeTests(unittest.TestCase):
 def test_valid(self):
  cid='A'*32
  with patch.object(b,'inspect',return_value={'classes':[dict(cid=cid,instrument_or_effect=True)]}),patch.object(b,'invoke',return_value=['C360/1\tPROBE','0\t1\t1']):
   self.assertEqual(b.probe('x',cid)['instance'],'released')
 def test_invalid(self):
  with self.assertRaises(ValueError):b.probe('x','bad')
 def test_unlisted(self):
  with patch.object(b,'inspect',return_value={'classes':[]}):
   with self.assertRaises(ValueError):b.probe('x','A'*32)
 def test_protocol(self):
  with patch.object(b,'inspect',return_value={'classes':[dict(cid='A'*32,instrument_or_effect=True)]}),patch.object(b,'invoke',return_value=['C360/1\tPROBE','-1\t1\t1']):
   with self.assertRaises(ValueError):b.probe('x','A'*32)
