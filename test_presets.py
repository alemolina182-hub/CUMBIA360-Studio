import unittest,tempfile,os,struct,base64,time
from unittest.mock import patch
from pathlib import Path
from preset_manager import api,profile,preset_info
import gui_api
class Presets(unittest.TestCase):
 def test_storage(self):
  with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{'C360_PRESETS':str(Path(d)/'p.db')}):
   i=api({'action':'save_profile','name':'Brass','profile':{}})['id'];api({'action':'favorite','id':i,'favorite':True});self.assertTrue(api({'action':'list'})['items'][0]['favorite']);self.assertEqual(api({'action':'list'})['items'][0]['meta']['velocities'],[100]);api({'action':'delete','id':i});self.assertEqual(api({'action':'list'})['items'],[])
 def test_preset(self):
  b=struct.pack('<4sI32sQ',b'VST3',1,b'A'*32,51)+b'abc'+struct.pack('<4sI4sQQ',b'List',1,b'Comp',48,3)
  self.assertEqual(preset_info(b)['chunks'],['Comp'])
  with self.assertRaises(ValueError):preset_info(b[:-1])
  with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{'C360_PRESETS':str(Path(d)/'p.db')}):
   data=base64.b64encode(b).decode();i=api(dict(action='import_preset',name='test',data=data))['id'];self.assertEqual(api(dict(action='download',id=i))['data'],data)
 def test_invalid(self):
  with self.assertRaises(ValueError):profile({'velocities':[100,100]})
  with self.assertRaises(ValueError):profile({'plan':{'low':60.5}})
 def test_offline_job(self):
  with tempfile.TemporaryDirectory() as d,patch.object(gui_api,'ROOT',Path(d)):
   gui_api.api(dict(action='offline_capture',session='test',profile={'plan':{'low':60,'high':60,'hold':.3,'release':.2}}))
   for _ in range(200):
    s=gui_api.api({'action':'status'})
    if s['status']!='running':break
    time.sleep(.05)
   self.assertEqual(s['status'],'done',s);self.assertEqual(s['completed'],1);self.assertTrue((Path(d)/'test/layers.json').exists())
