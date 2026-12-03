import unittest,tempfile,json,wave
from pathlib import Path
import numpy as np
from autosampler import Plan
from audio_capture import Capture
from multisampling import session
class Test(unittest.TestCase):
 def test_retry_resume_mapping(self):
  with tempfile.TemporaryDirectory() as d:
   calls=[]
   def capture(p,path):
    calls.append(p.low); c=Capture(22050,1,1)
    try:
     x=(.3*np.sin(np.arange(11025)*.1) if len(calls)>1 else np.zeros(11025)).astype('float32')[:,None]; c.callback(x,len(x),None,None); c.save(path)
    finally:c.close()
   plan=Plan(low=48,high=54,step=6); m=session(d,plan,capture); self.assertEqual(calls,[48,48,54]); self.assertEqual([z['root'] for z in json.loads(m.read_text())['zones']],[48,54]);
   with wave.open(str(Path(d)/'n048_v100.wav')) as w:self.assertEqual((w.getsampwidth(),w.getnchannels()),(2,1))
   session(d,plan,capture,resume=True); self.assertEqual(len(calls),3)
 def test_incomplete(self):
  with tempfile.TemporaryDirectory() as d:
   def fail(p,path):raise RuntimeError('overflow')
   with self.assertRaises(RuntimeError):session(d,Plan(low=60,high=60),fail,retries=0)
   self.assertFalse((Path(d)/'mapping.json').exists())
if __name__=='__main__':unittest.main()
