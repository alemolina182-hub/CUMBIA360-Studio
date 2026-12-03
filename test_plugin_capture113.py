import unittest,os,tempfile,json
from pathlib import Path
from unittest.mock import patch
from plugin_capture import capture
from plugin_state import state
from integration import export
@unittest.skipUnless(os.getenv('C360_JX10_PLUGIN'),'fixture missing')
class Capture(unittest.TestCase):
 def test_capture_export_resume(self):
    path=os.environ['C360_JX10_PLUGIN']; q=dict(path=path,cid='5653544D44416A6D6461206A78313000')
    with tempfile.TemporaryDirectory() as t,patch.dict(os.environ,{'C360_PRESETS':t+'/p.db'}),patch('native_bridge.scan',return_value={'plugins':[{'path':path}]}):
        p=Path(t); preset=state(dict(q,action='save_plugin_state',name='JX10'))['id']; req=dict(q,preset_id=preset,profile=dict(plan=dict(low=60,high=72,step=6,hold=1.,release=.5),velocities=[80,100]))
        m=capture(p/'session',req); self.assertTrue(json.loads(m.read_text())['complete']); self.assertEqual(len(list((p/'session').rglob('*.wav'))),6)
        with patch('plugin_capture.invoke',side_effect=AssertionError('unexpected render')):capture(p/'session',dict(req,resume=True))
        report=export(p/'session',p/'out','JX10','normal',100,3,'auto');print('Export',report)
        with self.assertRaises(ValueError):capture(p/'session',dict(req,resume=True,profile=dict(req['profile'],mod=1)))
        with self.assertRaises(ValueError):capture(p/'missing',dict(req,preset_id=''))
