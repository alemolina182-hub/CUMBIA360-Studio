import os, tempfile, unittest
from pathlib import Path
from native_bridge import invoke
@unittest.skipUnless(os.name!='nt' and os.getenv('C360_JX10_PLUGIN'),'Linux SDK fixture required')
class Window(unittest.TestCase):
 def test_unsupported_platform_no_preset(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'out.vstpreset'
   with self.assertRaisesRegex(ValueError,'requires Windows'):
    invoke(['--plugin-window',os.environ['C360_JX10_PLUGIN'],'5653544D44416A6D6461206A78313000','',str(p)])
   self.assertFalse(p.exists())
