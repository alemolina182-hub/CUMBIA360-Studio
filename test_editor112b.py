import unittest,os,tempfile,base64,wave,io
from unittest.mock import patch
import numpy as np
from plugin_state import state
from render_audio import render_plugin
@unittest.skipUnless(os.getenv('C360_JX10_PLUGIN'),'fixture missing')
class Editor(unittest.TestCase):
 def test_edit(self):
    path=os.environ['C360_JX10_PLUGIN'];q=dict(path=path,cid='5653544D44416A6D6461206A78313000')
    with tempfile.TemporaryDirectory() as t,patch.dict(os.environ,{'C360_PRESETS':t+'/p.db'}),patch('native_bridge.scan',return_value={'plugins':[{'path':path}]}):
        a=state(dict(q,action='save_plugin_state',name='edited',edits=[dict(id=6,value=.1)]))
        b=state(dict(q,action='plugin_parameters',preset_id=a['id']))
        self.assertAlmostEqual(next(p['value'] for p in b['parameters'] if p['id']==6),.1)
        x=render_plugin(q);y=render_plugin(dict(q,preset_id=a['id']))
        def pcm(r):
            with wave.open(io.BytesIO(base64.b64decode(r['wav']))) as w:return np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float)
        self.assertGreater(np.sqrt(np.mean((pcm(x)-pcm(y))**2)),10)
        print('Original RMS',x['rms'],'Edited RMS',y['rms'])
        for edits in [[dict(id=999999,value=.1)],[dict(id=6,value=2)],[dict(id=6,value=.1),dict(id=6,value=.2)]]:
            with self.assertRaises(ValueError):state(dict(q,action='save_plugin_state',name='invalid',edits=edits))
