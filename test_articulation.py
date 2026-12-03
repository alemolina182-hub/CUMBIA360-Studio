import unittest,tempfile,json,sys
from pathlib import Path
import numpy as np
from audio_capture import Capture
from autosampler import Plan
from articulation import capture_layers,select_layer,compare,controls
class TestLayers(unittest.TestCase):
 def test_capture_compare_export_resume(self):
  with tempfile.TemporaryDirectory() as d:
   calls=[]
   def capture(a,p,path):
    calls.append((a['name'],p.velocity,p.low)); c=Capture(22050,1,1)
    try:
     t=np.arange(11025)/22050; x=(.2*np.sin(2*np.pi*440*t)+p.velocity/127*.1*np.sin(2*np.pi*2200*t)).astype('float32')[:,None]; c.callback(x,len(x),None,None); c.save(path)
    finally:c.close()
   p=Plan(low=60,high=66,step=6); arts=[{'name':'normal'},{'name':'short','keyswitch':24}]; vs=[40,100,127]
   m=capture_layers(d,p,vs,arts,capture); self.assertEqual(len(calls),12); self.assertTrue(json.loads(m.read_text())['complete']); self.assertEqual(select_layer(d,'normal',90).name,'v100'); self.assertEqual(len(compare(d,'normal')),3); self.assertGreater(compare(d,'normal')[0]['mean_spectral_distance'],0)
   capture_layers(d,p,vs,arts,capture,resume=True); self.assertEqual(len(calls),12)
   sys.path.insert(0,str(Path(__file__).parent/'motor')); import smart,validate
   out=Path(d)/'export'; smart.run(select_layer(d,'normal'),out,2); validate.validate((out/'TROMPETA.hdr').read_bytes(),(out/'TROMPETA.bin').read_bytes())
 def test_controls_cleanup(self):
  events=[]
  with self.assertRaises(RuntimeError):
   with controls({'cc':[[1,80]],'keyswitch':24},Plan(),lambda kind,**kw:events.append((kind,kw)),wait=lambda x:None): raise RuntimeError('test')
  self.assertEqual([x[0] for x in events],['control_change','note_on','note_off','control_change']); self.assertEqual(events[-1][1]['value'],0)
 def test_invalid(self):
  with tempfile.TemporaryDirectory() as d:
   for vs,arts in [([100,100],[{'name':'normal'}]),([100],[{'name':'../bad'}]),([100],[{'name':'normal','keyswitch':48}])]:
    with self.assertRaises(ValueError): capture_layers(d,Plan(),vs,arts,None)
 def test_incomplete(self):
  with tempfile.TemporaryDirectory() as d:
   def fail(*args): raise RuntimeError('failed')
   with self.assertRaises(RuntimeError):capture_layers(d,Plan(low=60,high=60),[100],[{'name':'normal'}],fail,retries=0)
   with self.assertRaises(ValueError):select_layer(d,'normal')
if __name__=='__main__':unittest.main()
