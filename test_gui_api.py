import unittest,tempfile,time
from pathlib import Path
from unittest.mock import patch
import gui_api as g
class GuiTest(unittest.TestCase):
 def test_paths(self):
  for name in ('../bad','/tmp','a/b',''):
   with self.assertRaises(ValueError):g.path(name)
 def test_jobs(self):
  import threading
  ready=threading.Event()
  def work():
   ready.set();g.stop.wait(2);raise InterruptedError()
  g.launch(work);self.assertTrue(ready.wait(1))
  with self.assertRaises(ValueError):g.launch(lambda:None)
  g.api({'action':'cancel'})
  for _ in range(100):
   if g.api({'action':'status'})['status']=='cancelled':break
   time.sleep(.01)
  self.assertEqual(g.api({'action':'status'})['status'],'cancelled')
 def test_layers(self):
  with tempfile.TemporaryDirectory() as d,patch.object(g,'ROOT',Path(d)):
   p=g.path('test');p.mkdir();(p/'layers.json').write_text('{"complete":true,"layers":[]}')
   self.assertTrue(g.api({'action':'layers','session':'test'})['complete'])
