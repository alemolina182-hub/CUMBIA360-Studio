import unittest,tempfile,os
from pathlib import Path
from unittest.mock import patch
from offline import capture
from autosampler import Plan
from smart_export import run
from motor.validate import validate
class Smart108(unittest.TestCase):
 def test_export(self):
  with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{'C360_LIBRARY':str(Path(d)/'lib.db')}):
   p=Path(d)/'session';capture(p,Plan(low=60,high=66,step=6,hold=.3,release=.2),[60,100]);req=dict(output='optimized',name='Sine',family='Vientos',selection='spectral');r=run(p,req);q=r['report'];self.assertLessEqual(q['bytes'],81408);self.assertIn(q['selected_velocity'],[60,100]);self.assertIn('adpcm_snr_db',q['zones'][0]);self.assertIn('library',q);out=p/'exports/optimized';validate((out/'SINE.hdr').read_bytes(),(out/'SINE.bin').read_bytes());self.assertTrue((out/'SINE.c360inst').exists())
   with self.assertRaises(ValueError):run(p,dict(req,output='../bad'))
   with self.assertRaises(ValueError):run(p,req)
