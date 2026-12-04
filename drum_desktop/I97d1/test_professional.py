import tempfile, pathlib, tkinter as tk
import numpy as np
from scipy.io.wavfile import write
from integration_api import Session
from gui import Editor
with tempfile.TemporaryDirectory() as d:
 p=pathlib.Path(d)/'float.wav';write(p,22050,np.full(1000,1.5,dtype=np.float32));s=Session();s.change(lambda:s.bank.add(p));assert s.bank.render(0)[1]==1000;s.edit(0,gain_db=-6);assert s.bank.render(0)[1]==0;assert abs(s.bank.render(0)[0][0]-24634)<2;assert s.undo();assert s.bank.render(0)[1]==1000;assert s.redo();assert s.bank.render(0)[1]==0
 print('PASS float headroom, undo/redo')
 try:s.edit(0,start=2000)
 except ValueError:pass
 else:raise AssertionError('invalid edit accepted')
 assert s.bank.zones[0].start==0;assert len(s.audio(0,True)[0])==1000;assert s.describe()['budget']['used']==500
 print('PASS transactional edit, API preview and budget')
 root=tk.Tk();app=Editor(root);app.add_paths([p]);root.update();app.vars['fade_out_ms'].set('10');app.apply();assert app.bank.zones[0].fade_out_ms==10;app.undo();assert app.bank.zones[0].fade_out_ms==0;app.redo();assert app.bank.zones[0].fade_out_ms==10
 app.canvas.event_generate('<Button-1>',x=5,y=30);app.canvas.event_generate('<B1-Motion>',x=100,y=30);app.canvas.event_generate('<ButtonRelease-1>',x=100,y=30);root.update();assert app.bank.zones[0].start>0;app.undo();assert app.bank.zones[0].start==0;root.destroy();print('PASS GUI fade, undo/redo, real Tk marker events')
