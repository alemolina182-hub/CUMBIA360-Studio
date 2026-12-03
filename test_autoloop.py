import unittest,sys,tempfile,json
from pathlib import Path
import numpy as np
from scipy.io import wavfile
sys.path.insert(0,str(Path(__file__).parent/'motor'))
import autoloop,smart,validate
class TestLoop(unittest.TestCase):
 def test_sustain(self):
  x=.4*np.sin(2*np.pi*220*np.arange(22050)/22050); y,a,b,m,r=autoloop.optimize(x,20000);self.assertEqual(m,2);self.assertLess(r['pcm_seam'],.3);np.testing.assert_array_equal(x[:a-100],y[:a-100])
 def test_percussion(self):
  t=np.arange(22050)/22050;x=np.random.default_rng(3).normal(0,.2,len(t))*np.exp(-t*20);self.assertEqual(autoloop.optimize(x,20000)[3],0)
 def test_short(self):self.assertEqual(autoloop.optimize(np.ones(100),80)[3],0)
 def test_oneshot(self):self.assertEqual(autoloop.optimize(np.sin(np.arange(22050)*.1),20000,policy='oneshot')[3],0)
 def test_binary(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d); t=np.arange(22050)/22050;wavfile.write(p/'a.wav',22050,(12000*np.sin(2*np.pi*220*t)).astype('int16'));(p/'mapping.json').write_text(json.dumps(dict(velocity=100,group='test',zones=[dict(root=57,wav='a.wav',velocity_low=100,velocity_high=100,trim_start=0)])));smart.run(p,p/'out');o=p/'out';validate.validate((o/'TROMPETA.hdr').read_bytes(),(o/'TROMPETA.bin').read_bytes());r=json.loads((o/'report.json').read_text())['zones'][0];self.assertEqual(r['mode'],2);self.assertLess(r['adpcm_seam'],.5)
if __name__=='__main__':unittest.main()
