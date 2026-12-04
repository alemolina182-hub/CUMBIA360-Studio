import tempfile, pathlib, tkinter as tk
import hq
from bank_editor import Bank
from portable import save_portable,load_portable
from gui import Editor
with tempfile.TemporaryDirectory() as d:
 p=pathlib.Path(d); wav=p/'kick.wav';hq.preview(wav,[10000]*2205);b=Bank('TEST');b.add(wav);b.add(wav);b.zones[0].start=100;b.zones[0].gain_db=-3;expected=b.render(0);save_portable(b,p/'test.c360bank');wav.unlink();c=load_portable(p/'test.c360bank',p/'assets');assert c.render(0)==expected;assert c.budget()==b.budget() if wav.exists() else c.budget()['used']==2156;print('PASS portable recovery without originals')
 root=tk.Tk();app=Editor(root);app.bank=c;app.refresh();root.update();app.vars['gain_db'].set('-6');app.apply();assert c.zones[0].gain_db==-6;app.move(1);assert c.zones[1].gain_db==-6;app.change_zoom(2,2);root.update();assert app.canvas.find_all();root.destroy();print('PASS GUI launch, waveform, edit, reorder, zoom')
