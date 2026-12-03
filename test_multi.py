import sys,io,zipfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'motor'))
import multi, numpy as np, soundfile as sf
class Test(unittest.TestCase):
 def test_template(self):
  import os
  path=os.environ.get('C360_NKM_FIXTURE')
  if not path:self.skipTest('Provide ConvertWithMoss NKM template')
  m=multi.Multi(Path(path).read_bytes());self.assertEqual(len(m.programs),1);self.assertEqual(len(m.programs[0]['mapping']['zones']),31)
  with self.assertRaises(ValueError):m.convert(0,b'PK\x05\x06'+bytes(18),6,True)
  b=io.BytesIO()
  with zipfile.ZipFile(b,'w') as z:
   for zone in m.programs[0]['mapping']['selected']:
    f=io.BytesIO();t=np.arange(44100)/44100;sf.write(f,.3*np.sin(2*np.pi*440*2**((zone['root']-69)/12)*t),44100,format='WAV',subtype='PCM_16');z.writestr(zone['sample'],f.getvalue())
  n,h,d,r=m.convert(0,b.getvalue(),6,True);self.assertLessEqual(len(d),81408);self.assertEqual(len(r['zones']),6)
 def test_invalid(self):
  with self.assertRaises(ValueError):multi.Multi(b'bad')
if __name__=='__main__':unittest.main()
