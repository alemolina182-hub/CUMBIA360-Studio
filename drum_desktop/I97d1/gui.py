"""CUMBIA 360 standalone Tk editor; Windows playback via winsound."""
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
import tempfile, pathlib, sys, time
from integration_api import Session
from bank_editor import Bank
from portable import save_portable,load_portable
class Editor:
 def __init__(self,root):
  self.root=root; self.bank=Bank(); self.session=Session(self.bank); self.play_token=0; self.drag_before=None; self.tmp=tempfile.TemporaryDirectory(); self.i=0; self.zoom=1.; self.vertical=1.; self.drag=None
  root.title('CUMBIA 360 | DRUM BANK BUILDER'); root.geometry('1000x650'); root.configure(bg='#101018')
  style=ttk.Style(); style.theme_use('clam'); style.configure('.',background='#20202c',foreground='#eeeeee',fieldbackground='#20202c'); style.configure('TButton',padding=6)
  top=ttk.Frame(root); top.pack(fill='x'); self.name=tk.StringVar(value='DRUMS'); ttk.Entry(top,textvariable=self.name,width=12).pack(side='left')
  for label,fn in [('Add WAV',self.add),('Open project',self.open),('Save project',self.save),('Export bank',self.export),('Optimize export',lambda:self.export(True)),('Undo',self.undo),('Redo',self.redo)]: ttk.Button(top,text=label,command=lambda f=fn:self.safe(f)).pack(side='left')
  body=ttk.Frame(root); body.pack(fill='both',expand=True,padx=12,pady=12); left=ttk.Frame(body); left.pack(side='left',fill='y'); self.lst=tk.Listbox(left,bg='#161620',fg='#00f5ff',width=30,exportselection=False); self.lst.pack(fill='both',expand=True); self.lst.bind('<<ListboxSelect>>',self.select)
  for label,fn in [('Move up',lambda:self.move(-1)),('Move down',lambda:self.move(1)),('Remove',self.remove)]: ttk.Button(left,text=label,command=lambda f=fn:self.safe(f)).pack(fill='x')
  right=ttk.Frame(body); right.pack(side='left',fill='both',expand=True,padx=12); self.canvas=tk.Canvas(right,bg='#080810',height=260,highlightthickness=0); self.canvas.pack(fill='both',expand=True); self.canvas.bind('<Configure>',lambda e:self.draw()); self.canvas.bind('<Button-1>',self.press); self.canvas.bind('<B1-Motion>',self.motion); self.canvas.bind('<ButtonRelease-1>',self.release)
  self.vars={}; controls=ttk.Frame(right); controls.pack(fill='x')
  for j,(key,label) in enumerate([('start','Start (frames)'),('end','End (frames)'),('gain_db','Gain dB'),('fade_in_ms','Fade in ms'),('fade_out_ms','Fade out ms')]):
   ttk.Label(controls,text=label).grid(row=0,column=j); v=tk.StringVar(value='0'); self.vars[key]=v; ent=ttk.Entry(controls,textvariable=v,width=11); ent.grid(row=1,column=j); ent.bind('<Return>',lambda e:self.safe(self.apply))
  ttk.Button(right,text='Apply edits',command=lambda:self.safe(self.apply)).pack(anchor='w'); bar=ttk.Frame(right); bar.pack(fill='x')
  for label,fn in [('Zoom +',lambda:self.change_zoom(2,1)),('Zoom −',lambda:self.change_zoom(.5,1)),('Amplitude +',lambda:self.change_zoom(1,2)),('Amplitude −',lambda:self.change_zoom(1,.5)),('PCM play',lambda:self.play(False)),('ADPCM play',lambda:self.play(True)),('Stop',self.stop)]: ttk.Button(bar,text=label,command=lambda f=fn:self.safe(f)).pack(side='left')
  self.status=tk.StringVar(value='Add WAV files'); ttk.Label(right,textvariable=self.status).pack(anchor='w'); self.refresh()
  root.bind('<Control-z>',lambda e:self.safe(self.undo)); root.bind('<Control-y>',lambda e:self.safe(self.redo))
  try:
   from tkinterdnd2 import DND_FILES
   self.lst.drop_target_register(DND_FILES); self.lst.dnd_bind('<<Drop>>',lambda e:self.safe(lambda:self.add_paths(root.tk.splitlist(e.data))))
  except (ImportError,AttributeError,tk.TclError): pass
 def history(self):
  if self.session.bank is not self.bank:self.session=Session(self.bank)
  return self.session
 def undo(self):
  if self.history().undo():self.stop();self.refresh()
 def redo(self):
  if self.history().redo():self.stop();self.refresh()
 def release(self,e):
  if self.drag_before is not None:self.history().checkpoint(self.drag_before)
  self.drag=None;self.drag_before=None
 def safe(self,f):
  try:f()
  except Exception as e:messagebox.showerror('CUMBIA 360',str(e))
 def add(self):
  self.add_paths(filedialog.askopenfilenames(filetypes=[('WAV','*.wav')]))
 def add_paths(self,paths):
  self.history().change(lambda:[self.bank.add(p) for p in paths]);self.refresh()
 def refresh(self):
  self.lst.delete(0,'end')
  for j,z in enumerate(self.bank.zones):self.lst.insert('end',f'{j+1:02}  {pathlib.Path(z.path).name}')
  if self.bank.zones:
   self.i=min(self.i,len(self.bank.zones)-1); self.lst.selection_set(self.i); self.sync()
  else:self.canvas.delete('all'); self.status.set('Add WAV files')
 def select(self,e):
  if self.lst.curselection():self.stop();self.i=self.lst.curselection()[0]; self.sync()
 def sync(self):
  z=self.bank.zones[self.i]; n=len(self.bank.source(z.path))
  for k,v in self.vars.items():v.set(str(n if k=='end' and z.end is None else getattr(z,k)))
  self.draw(); b=self.bank.budget(); self.status.set(f"{len(self.bank.zones)}/16 zones | {b['used']:,}/{b['capacity']:,} bytes | clipped frames: {self.bank.render(self.i)[1]}")
 def apply(self):
  self.history().edit(self.i,**{k:(int(v.get()) if k in ('start','end') else float(v.get())) for k,v in self.vars.items()})
  self.sync()
 def span(self):
  z=self.bank.zones[self.i]; n=len(self.bank.source(z.path)); end=z.end or n; length=max(1,int(n/self.zoom)); a=max(0,min(n-length,(z.start+end-length)//2)); return a,a+length
 def draw(self):
  c=self.canvas;c.delete('all')
  if not self.bank.zones:return
  import numpy as np
  z=self.bank.zones[self.i]; x=self.bank.source(z.path); a,b=self.span(); w=max(2,c.winfo_width()); h=max(2,c.winfo_height()); end=z.end or len(x); pos=lambda v:(v-a)*w/(b-a)
  c.create_rectangle(pos(z.start),0,pos(end),h,fill='#12313a',outline=''); c.create_line(0,h/2,w,h/2,fill='#444455')
  for j,chunk in enumerate(np.array_split(x[a:b],min(w,b-a))):
   c.create_line(j,h/2-min(1,max(-1,float(chunk.max())/32768*self.vertical))*h/2,j,h/2-min(1,max(-1,float(chunk.min())/32768*self.vertical))*h/2,fill='#00f5ff')
  for ms,rev in [(z.fade_in_ms,False),(z.fade_out_ms,True)]:
   n=min(end-z.start,round(ms*22.05))
   if n:
    c.create_line(pos(end-n if rev else z.start),0 if rev else h/2,pos(end if rev else z.start+n),h/2 if rev else 0,fill='#ffb000',width=2)
  for v,col in [(z.start,'#39ff14'),(end,'#ff1493')]:c.create_line(pos(v),0,pos(v),h,fill=col,width=3)
 def press(self,e):
  if not self.bank.zones:return
  self.drag_before=self.history().snapshot(); a,b=self.span(); p=a+e.x*(b-a)/max(1,self.canvas.winfo_width()); z=self.bank.zones[self.i]; self.drag='start' if abs(p-z.start)<abs(p-(z.end or len(self.bank.source(z.path)))) else 'end'; self.dragspan=(a,b); self.motion(e)
 def motion(self,e):
  if not self.drag:return
  a,b=self.dragspan; z=self.bank.zones[self.i]; n=len(self.bank.source(z.path)); p=round(a+e.x*(b-a)/max(1,self.canvas.winfo_width())); p=max(0,min(n,p));
  if self.drag=='start':z.start=min(p,(z.end or n)-1)
  else:z.end=max(z.start+1,p)
  self.sync()
 def change_zoom(self,x,y):self.zoom=max(1,min(64,self.zoom*x)); self.vertical=max(.25,min(16,self.vertical*y)); self.draw()
 def move(self,d):
  j=self.i+d
  if 0<=j<len(self.bank.zones):self.history().change(lambda:self.bank.move(self.i,j));self.i=j;self.refresh()
 def remove(self):
  if self.bank.zones:self.history().change(lambda:self.bank.zones.pop(self.i));self.refresh()
 def save(self):
  p=filedialog.asksaveasfilename(defaultextension='.c360bank');
  if p:self.bank.name=self.name.get();save_portable(self.bank,p)
 def open(self):
  p=filedialog.askopenfilename(filetypes=[('C360 bank','*.c360bank')]);
  if p:self.bank=load_portable(p,tempfile.mkdtemp(dir=self.tmp.name));self.name.set(self.bank.name);self.i=0;self.refresh()
 def export(self,optimize=False):
  p=filedialog.asksaveasfilename(defaultextension='.hdr');
  if p:self.bank.name=self.name.get();self.bank.export(p,optimize=optimize);messagebox.showinfo('CUMBIA 360','Bank exported')
 def play(self,compressed):
  import winsound
  self.stop(); p=pathlib.Path(self.tmp.name)/'preview.wav';self.bank.preview(self.i,p,compressed);winsound.PlaySound(str(p),winsound.SND_FILENAME|winsound.SND_ASYNC); self.play_token+=1; self.cursor(self.play_token,time.monotonic(),self.i)
 def cursor(self,token,t,i):
  if token!=self.play_token or i!=self.i or not self.bank.zones:return
  z=self.bank.zones[i]; end=z.end or len(self.bank.source(z.path)); frame=z.start+(time.monotonic()-t)*22050
  self.canvas.delete('cursor')
  if frame>=end:return
  a,b=self.span(); x=(frame-a)*self.canvas.winfo_width()/(b-a)
  self.canvas.create_line(x,0,x,self.canvas.winfo_height(),fill='white',tags='cursor');self.root.after(25,lambda:self.cursor(token,t,i))
 def stop(self):
  self.play_token+=1; self.canvas.delete('cursor')
  if sys.platform=='win32':
   import winsound;winsound.PlaySound(None,0)
if __name__=='__main__':
 try:
  from tkinterdnd2 import TkinterDnD
  root=TkinterDnD.Tk()
 except ImportError:root=tk.Tk()
 app=Editor(root);root.mainloop()
