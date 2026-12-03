'''Experimental unprotected Kontakt 5+ multi reader. Structure adapted from
ConvertWithMoss, Jürgen Moßgraber (2019–2026), LGPL-3.0. No decryption.'''
import mapper as m
import io, zipfile, tempfile, json, re, base64
from pathlib import Path
import soundfile as sf
import smart, validate, ncw
from scipy.io import wavfile
class Multi:
 def __init__(self,raw,velocity=100):
  if not 1<=velocity<=127: raise ValueError('Velocity inválida')
  self.velocity=velocity;self.programs=[]
  presets=list(dict.fromkeys(d for t,d in m.collect(raw) if t==109))
  if len(presets)!=1: raise ValueError('Contenedor sin preset único legible')
  r=m.Reader(presets[0]);r.take(8)
  if r.num('I')!=1:raise ValueError('Diccionario no compatible')
  n=r.num('I');r.num('I');cs=m.chunks(r.take(n));fl=[(t,d) for t,d in cs if t in (0x3d,0x4b)]
  if len(fl)!=1:raise ValueError('Lista de archivos ambigua')
  names=m.files(fl[0][1],fl[0][0])
  for t,d in cs:
   if t!=3:continue
   _,_,children=m.structure(m.Reader(d))
   for t,d in children:
    if t!=0x37:continue
    q=m.Reader(d);flags=q.num('Q')
    for slot in range(64):
     if not flags>>slot&1:continue
     if q.num('H')!=0x29:raise ValueError('Slot no compatible')
     _,_,cc=m.structure(m.Reader(q.block()))
     for t,d in cc:
      if t!=0x36:continue
      p=m.Reader(d);count=p.num('I')
      if count>128:raise ValueError('Demasiados programas')
      for program in range(count):
       _,pub,ch=m.structure(p);name=m.Reader(pub).text();mapping=m.parse_zones(ch,names,velocity)
       self.programs.append(dict(slot=slot,program=program,name=name,mapping=mapping))
      if p.left():raise ValueError('Datos extra en programas')
    if q.left():raise ValueError('Datos extra en slots')
  if not self.programs:raise ValueError('Sin programas de banco compatibles')
 def groups(self):
  return [dict(id=i,name=f"Slot {p['slot']+1} / {p['program']+1}: {p['name']} — {g['name']}",count=sum(z['group']==g['id'] for z in p['mapping']['selected']),reverse=g['reverse'],release_trigger=g['release_trigger']) for i,(p,g) in enumerate(self.choices())]
 def choices(self):return [(p,g) for p in self.programs for g in p['mapping']['groups']]
 def convert(self,i,archive,count,sustain):
  if not 0<=i<len(self.choices()) or not 1<=count<=16:raise ValueError('Selección inválida')
  p,g=self.choices()[i];zs=[dict(z) for z in p['mapping']['selected'] if z['group']==g['id']]
  if not zs or g['reverse'] or g['release_trigger'] or not g['key_tracking']:raise ValueError('Grupo no compatible')
  if not sustain:raise ValueError('Este motor experimental requiere sostenimiento automático')
  with tempfile.TemporaryDirectory() as tmp,zipfile.ZipFile(io.BytesIO(archive)) as zf:
   folder=Path(tmp);idx={}
   for f in zf.infolist():
    if not f.is_dir():idx.setdefault(f.filename.replace('\\','/').split('/')[-1].casefold(),[]).append(f)
   for j,z in enumerate(zs):
    name=z['sample'].replace('\\','/').split('/')[-1];matches=idx.get(name.casefold(),[])
    if len(matches)!=1:raise ValueError('Sample ausente o ambiguo: '+name)
    f=matches[0]
    if f.file_size>40*1024*1024:raise ValueError('Sample demasiado grande')
    raw=zf.read(f);dest=folder/f'{j}.wav';ext=Path(name).suffix.lower()
    if ext=='.ncw':src=folder/f'{j}.ncw';src.write_bytes(raw);ncw.write_wav(src,dest)
    elif ext in ('.wav','.flac'):
     with sf.SoundFile(io.BytesIO(raw)) as audio:
      if audio.frames>10_000_000 or audio.channels not in (1,2):raise ValueError('Audio fuera de límites')
      rate=audio.samplerate;x=audio.read(dtype='int16');wavfile.write(dest,rate,x)
    else:raise ValueError('Formato de sample no compatible')
    z['wav']=dest.name
   (folder/'mapping.json').write_text(json.dumps(dict(velocity=self.velocity,group=g,zones=zs)));out=folder/'out';smart.run(folder,out,count,policy='auto' if sustain else 'oneshot')
   h=bytearray(next(out.glob('*.hdr')).read_bytes());d=next(out.glob('*.bin')).read_bytes();name=re.sub('[^A-Z0-9]','',p['name'].upper())[:8] or 'MULTI';h[8:16]=name.encode().ljust(8,b'\0');validate.validate(h,d);report=json.loads((out/'report.json').read_text());report.update(program=p['name'],slot=p['slot'],warning='Loops generados; mezcla, scripts y MIDI del multi no reproducidos.');return name,bytes(h),d,report
