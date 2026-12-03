import unittest, base64, io, wave
from render_audio import render_reference
class RenderTest(unittest.TestCase):
    def test_wav(self):
        d=render_reference({});self.assertFalse(d['plugin_rendered']);self.assertGreater(d['rms'],0)
        with wave.open(io.BytesIO(base64.b64decode(d['wav']))) as w:self.assertEqual(w.getnframes(),d['frames'])
    def test_invalid(self):
        with self.assertRaises(ValueError):render_reference({'note':128})
    def test_expression(self):
        a=render_reference({});b=render_reference({'bend':16383,'mod':127});self.assertNotEqual(a['wav'],b['wav'])
