import unittest,tempfile,json
from pathlib import Path
from autosampler import Plan
from offline import capture
from integration import export
from motor.validate import validate
class OfflineTest(unittest.TestCase):
    def test_layers_resume_export(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); s=p/'session'; plan=Plan(low=60,high=66,step=6,hold=.3,release=.2)
            args=(s,plan,[60,100],[{'name':'normal'},{'name':'vibrato','cc':[[1,80]]}])
            capture(*args); m=json.loads((s/'layers.json').read_text());self.assertTrue(m['complete']);self.assertEqual(len(m['layers']),4)
            wav=s/'normal/v100/n060_v100.wav'; original=wav.read_bytes();wav.write_bytes(b'broken');capture(*args,resume=True);self.assertEqual(wav.read_bytes(),original)
            export(s,p/'out','TEST',count=2);validate((p/'out/TEST.hdr').read_bytes(),(p/'out/TEST.bin').read_bytes())
            with self.assertRaises(ValueError):capture(*args,resume=True,mod=50)
    def test_unsupported(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):capture(d,Plan(),articulations=[{'name':'switch','keyswitch':24}])
