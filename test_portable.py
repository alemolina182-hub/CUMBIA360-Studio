import tempfile,base64,zipfile,io,json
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
       bank.DB=Path(t)/'source.sqlite'; ids=[]
       for archive in ['C360_test_private.zip','C360_Trompeta_private_v04.zip']:
           with zipfile.ZipFile(Path(__import__('os').environ.get('C360_TEST_FIXTURES','/mnt/data'))/archive) as z:
               for h in z.namelist():
                   if h.endswith('.hdr'):
                       ids.append(bank.run(dict(action='add',hdr=base64.b64encode(z.read(h)),bin=base64.b64encode(z.read(h[:-4]+'.bin'))))['id'])
       assert len(ids)==4
       bank.run(dict(action='save_bank',name='Live',slots=ids))
       exports={k:bank.run(dict(action='portable_export',kind=k,selection=sel))['file'] for k,sel in [('inst',ids[0]),('bank','Live'),('lib',None)]}
       for k,v in exports.items():
           bank.DB=Path(t)/(k+'.sqlite');r=bank.run(dict(action='portable_import',file=v));assert r['instruments']==(1 if k=='inst' else 4);assert r['banks']==(0 if k=='inst' else 1);print(k,'roundtrip PASS')
           bank.run(dict(action='portable_import',file=v)); l=bank.run(dict(action='list'));assert len(l['instruments'])==r['instruments'];assert len(l['banks'])==2*r['banks'];print(k,'collision PASS')
       raw=base64.b64decode(exports['lib']);out=io.BytesIO()
       with zipfile.ZipFile(io.BytesIO(raw)) as z,zipfile.ZipFile(out,'w') as w:
           for n in z.namelist():
               b=z.read(n);w.writestr(n,bytes([b[0]^1])+b[1:] if n.endswith('.bin') else b)
       before=bank.run(dict(action='list'))
       try: bank.run(dict(action='portable_import',file=base64.b64encode(out.getvalue())));raise RuntimeError('accepted corruption')
       except ValueError: pass
       assert before==bank.run(dict(action='list'));print('corruption / atomicity PASS')
