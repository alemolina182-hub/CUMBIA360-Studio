import unittest,tempfile,json
from pathlib import Path
from vstscan import scan
class Scanner(unittest.TestCase):
    def test_bundle_and_file(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);b=p/'Kontakt.vst3'/'Contents/Resources';b.mkdir(parents=True);(b/'moduleinfo.json').write_text(json.dumps({'Factory Info':{'Vendor':'Test'},'Classes':[{'Name':'Instrument','CID':'test'}]}));(b/'nested.vst3').touch();(p/'Synth.VST3').touch();(p/'ignore.dll').touch();r=scan([p,p]);self.assertEqual(len(r['plugins']),2);self.assertEqual(r['plugins'][0]['vendor'],'Test');self.assertEqual(r['plugins'][0]['classes'][0]['Name'],'Instrument')
    def test_invalid_metadata(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'X.vst3'/'Contents/Resources';p.mkdir(parents=True);(p/'moduleinfo.json').write_text('{');self.assertIn('metadata_warning',scan([t])['plugins'][0])
    def test_missing(self):
        with tempfile.TemporaryDirectory() as t:self.assertEqual(scan([Path(t)/'missing'])['plugins'],[])
