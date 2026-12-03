import unittest,tempfile,json
from pathlib import Path
import numpy as np
from autosampler import Plan
from audio_capture import Capture
from multisampling import session,digest
from integration import export
class Regression(unittest.TestCase):
 def test_corruption_resume_export(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d); layer=root/'normal/v100'; calls=[]; progress=[]
   def record(p,path):
    calls.append(p.low); c=Capture(22050,1,1)
    try:
     x=(.3*np.sin(np.arange(11025)*.1)).astype('float32')[:,None]; c.callback(x,len(x),None,None); c.save(path)
    finally:c.close()
   plan=Plan(low=60,high=66,step=6)
   m=session(layer,plan,record,progress=lambda:progress.append(1)); self.assertEqual(len(progress),2)
   (root/'layers.json').write_text(json.dumps(dict(complete=True,layers=[dict(articulation='normal',velocity=100)])))
   z=json.loads(m.read_text())['zones'][0]; f=layer/z['wav']; self.assertEqual(z['sha256'],digest(f)); f.write_bytes(b'bad')
   with self.assertRaisesRegex(ValueError,'SHA256'):export(root,root/'out','test')
   session(layer,plan,record,resume=True,progress=lambda:progress.append(1)); self.assertEqual(calls,[60,66,60]); self.assertEqual(len(progress),4)
   export(root,root/'out','test',count=2); self.assertTrue((root/'out/TEST.bin').exists())
