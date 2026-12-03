import tempfile,base64,zipfile
from pathlib import Path
import server,bank
import unittest, os
from unittest.mock import patch
class LegacyFixtureTest(unittest.TestCase):
 def test_roundtrip(self):
  root=Path(os.environ.get('C360_TEST_FIXTURES','/mnt/data'))
  if not all((root/f).is_file() for f in ('C360_test_private.zip','C360_Trompeta_private_v04.zip')): self.skipTest('Private fixtures not supplied')
  with patch.object(bank,'DB',bank.DB):
   with tempfile.TemporaryDirectory() as t:
       bank.DB=Path(t)/'test.sqlite'; ids=[]
       for archive in ['C360_test_private.zip','C360_Trompeta_private_v04.zip']:
           with zipfile.ZipFile(Path(__import__('os').environ.get('C360_TEST_FIXTURES','/mnt/data'))/archive) as z:
               for h in z.namelist():
                   if h.endswith('.hdr'):
                       r=bank.run(dict(action='add',hdr=base64.b64encode(z.read(h)),bin=base64.b64encode(z.read(h[:-4]+'.bin')),family='Prueba'));ids.append(r['id'])
       assert len(ids)==4
       bank.run(dict(action='save_bank',name='Live',slots=ids));r=bank.run(dict(action='list'));assert len(r['instruments'])==4 and r['banks'][0]['slots']==ids
       for i in ids: assert bank.run(dict(action='get',id=i))['bin']
       try: bank.run(dict(action='delete',id=ids[0]));raise RuntimeError('delete allowed')
       except ValueError: pass
       bank.run(dict(action='delete_bank',name='Live'));bank.run(dict(action='delete',id=ids[0]));assert len(bank.run(dict(action='list'))['instruments'])==3
       print('PASS: 4 imports, persistence, bank assignment, retrieval, deletion protection and deletion')
