import unittest, subprocess, sys
from unittest.mock import patch
import native_bridge as b
class NativeTests(unittest.TestCase):
 def test_core(self):
  self.assertEqual(b.status()['mode'],'CORE_ONLY')
 def test_no_sdk(self):
  with self.assertRaisesRegex(ValueError,'SDK adapter'): b.invoke(['--inspect','fake.vst3'])
 def test_timeout(self):
  with patch('native_bridge.subprocess.run',side_effect=subprocess.TimeoutExpired('x',1)):
   with self.assertRaisesRegex(ValueError,'agotado'): b.invoke(['--status'],exe=sys.executable)
 def test_crash(self):
  with patch('native_bridge.subprocess.run',return_value=subprocess.CompletedProcess([], -11,b'',b'')):
   with self.assertRaisesRegex(ValueError,'-11'): b.invoke(['--status'],exe=sys.executable)
 def test_unlisted(self):
  with patch('native_bridge.scan',return_value={'plugins':[]}):
   with self.assertRaisesRegex(ValueError,'no encontrado'): b.inspect('fake.vst3')
