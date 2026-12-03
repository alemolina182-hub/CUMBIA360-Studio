import os, unittest
from unittest.mock import patch
import native_bridge as b
@unittest.skipUnless(os.environ.get('C360_REAL_PLUGIN'), 'Requires compiled official example')
class RealSDK(unittest.TestCase):
 def test_plugin(self):
  p=os.environ['C360_REAL_PLUGIN']
  self.assertEqual(b.status()['mode'],'SDK')
  with patch('native_bridge.scan',return_value={'plugins':[{'path':p}]}):
   classes=b.inspect(p)['classes']
   c=next(c for c in classes if c['name']=='ADelay')
   result=b.probe(p,c['cid'])
   self.assertEqual(result['audio_inputs'],1)
   self.assertEqual(result['audio_outputs'],1)
   self.assertFalse(result['audio_rendered'])
