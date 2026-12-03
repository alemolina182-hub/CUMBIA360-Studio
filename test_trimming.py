import unittest,tempfile,json
import numpy as np
from trimming import trim,TrimConfig
from multisampling import session
from autosampler import Plan
from audio_capture import Capture
class TestTrim(unittest.TestCase):
 def test_padding(self):
  x=np.r_[np.zeros(4410),.3*np.sin(np.arange(22050)*.1),np.zeros(8820)]; y,r=trim(x,44100); self.assertGreater(r['removed_frames'],5000); self.assertTrue(np.array_equal(y[4410-r['trim_start']:26460-r['trim_start']],x[4410:26460]))
 def test_sustain(self):
  x=.2*np.sin(np.arange(22050)*.1); y,r=trim(x,22050); np.testing.assert_array_equal(x,y)
 def test_silence(self):
  with self.assertRaises(ValueError):trim(np.zeros(1000),22050)
 def test_slow_attack(self):
  x=np.r_[np.zeros(2205),np.linspace(0,.3,11025)*np.sin(np.arange(11025)*.1),np.zeros(2205)]; y,r=trim(x,22050); self.assertLessEqual(r['trim_start'],2205)
 def test_session(self):
  with tempfile.TemporaryDirectory() as d:
   def capture(p,path):
    x=np.r_[np.zeros(4410),.3*np.sin(np.arange(11025)*.1),np.zeros(4410)].astype('float32')[:,None]; c=Capture(22050,1,2)
    try:c.callback(x,len(x),None,None);c.save(path)
    finally:c.close()
   m=session(d,Plan(low=60,high=60),capture,trim_config=TrimConfig()); z=json.loads(m.read_text())['zones'][0]; self.assertGreater(z['removed_frames'],0)
