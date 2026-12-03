import unittest, os, tempfile
from unittest.mock import patch
from plugin_state import state
from render_audio import render_plugin
from preset_manager import api
@unittest.skipUnless(os.getenv('C360_JX10_PLUGIN'),'fixture missing')
class State(unittest.TestCase):
 def test_roundtrip(self):
    path=os.environ['C360_JX10_PLUGIN'];q=dict(path=path,cid='5653544D44416A6D6461206A78313000')
    with tempfile.TemporaryDirectory() as t,patch.dict(os.environ,{'C360_PRESETS':t+'/p.db'}),patch('native_bridge.scan',return_value={'plugins':[{'path':path}]}):
        a=state(dict(q,action='save_plugin_state',name='JX10'));self.assertGreater(len(a['parameters']),10)
        b=state(dict(q,action='plugin_parameters',preset_id=a['id']));self.assertEqual(a['parameters'],b['parameters']);self.assertTrue(b['restored'])
        x=render_plugin(q);y=render_plugin(dict(q,preset_id=a['id']));self.assertGreater(y['rms'],.001);self.assertAlmostEqual(x['rms'],y['rms'],places=3)
        self.assertEqual(api({'action':'list'})['items'][0]['id'],a['id'])
