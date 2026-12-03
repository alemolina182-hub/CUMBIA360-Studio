import unittest,tempfile,json,wave
from pathlib import Path
import numpy as np
import integration,bank
class TestExport(unittest.TestCase):
 def test_export(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d); bank.DB=root/'db.sqlite'; folder=root/'capture'; layer=folder/'normal'/'v100'; layer.mkdir(parents=True)
   zones=[]
   for note,n in [(60,4000),(66,180000)]:
    name=f'{note}.wav'; x=(10000*np.sin(np.arange(n)*.1)).astype('<i2')
    with wave.open(str(layer/name),'wb') as w:w.setparams((1,2,22050,0,'NONE',''));w.writeframes(x.tobytes())
    zones.append(dict(root=note,wav=name,velocity_low=100,velocity_high=100,trim_start=0))
   (layer/'mapping.json').write_text(json.dumps(dict(velocity=100,group='normal',zones=zones)))
   (folder/'layers.json').write_text(json.dumps(dict(complete=True,layers=[dict(articulation='normal',velocity=100)])))
   r=integration.export(folder,root/'out','Brass',count=2,save=True,policy='oneshot'); self.assertEqual(r['bytes'],81408); self.assertTrue((root/'out/BRASS.c360inst').exists()); self.assertEqual(len(bank.run(dict(action='list'))['instruments']),1)
   r2=integration.export(folder,root/'out2','Brass',count=2,save=True,policy='oneshot'); self.assertTrue(r2['library']['reused'])
   with self.assertRaises(ValueError):integration.export(folder,root/'out','Brass')
if __name__=='__main__':unittest.main()
