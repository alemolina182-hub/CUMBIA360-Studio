import tempfile, unittest, struct
from pathlib import Path
from release_check import validate
from packaging_assets import REQUIRED
class Release(unittest.TestCase):
 def test_layout_and_architecture(self):
    with tempfile.TemporaryDirectory() as t:
        p=Path(t); q=p/'_internal'; (q/'native').mkdir(parents=True); (q/'motor').mkdir()
        pe=b'MZ'+bytes(58)+struct.pack('<I',64)+b'PE\0\0d\x86'
        for f in (p/'CUMBIA360Studio.exe',q/'native/c360_native.exe'): f.write_bytes(pe)
        for n in REQUIRED:
            (q/n).parent.mkdir(parents=True,exist_ok=True); (q/n).touch()
        self.assertEqual(validate(p)['runtime'],'NOT_RUN')
        (q/'ui.mjs').unlink()
        with self.assertRaises(ValueError):validate(p)
        (q/'ui.mjs').touch();(p/'CUMBIA360Studio.exe').write_bytes(pe[:-2]+b'L\x01')
        with self.assertRaises(ValueError):validate(p)
