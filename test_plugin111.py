import unittest, os, wave, base64, io
from unittest.mock import patch
from render_audio import render_plugin
@unittest.skipUnless(os.getenv('C360_JX10_PLUGIN'),'JX10 fixture unavailable')
class RealPlugin(unittest.TestCase):
    def test_render(self):
        path=os.environ['C360_JX10_PLUGIN'];cid='5653544D44416A6D6461206A78313000'
        with patch('native_bridge.scan',return_value={'plugins':[{'path':path}]}):
            r=render_plugin(dict(path=path,cid=cid,note=60,velocity=100))
        self.assertTrue(r['plugin_rendered']);self.assertGreater(r['rms'],.001);self.assertEqual(r['source_channels'],2)
        with wave.open(io.BytesIO(base64.b64decode(r['wav']))) as w:self.assertEqual(w.getnframes(),r['frames'])
    def test_unlisted(self):
        with patch('native_bridge.scan',return_value={'plugins':[]}):
            with self.assertRaises(ValueError):render_plugin(dict(path='/nonexistent',cid='x'))
