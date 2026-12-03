# SPDX-License-Identifier: GPL-3.0-only
"""Restricted SFZ / Decent Sampler importer. No external file access."""
import io, re, zipfile, posixpath, xml.etree.ElementTree as ET, math, struct,zlib
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
import smart, sampleio as s, validate

def path(p):
    p=p.replace('\\','/'); p=posixpath.normpath(p)
    if p.startswith(('/', '../')) or p=='..' or ':' in p: raise ValueError('Ruta externa no permitida')
    return p

def note(x):
    if str(x).isdigit(): n=int(x)
    else:
        m=re.fullmatch(r'([A-Ga-g])([#b]?)(-?\d+)',str(x));
        if not m: raise ValueError('Nota inválida: '+str(x))
        n=(int(m[3])+1)*12+dict(C=0,D=2,E=4,F=5,G=7,A=9,B=11)[m[1].upper()]+{'':0,'#':1,'b':-1}[m[2]]
    if not 0<=n<=127: raise ValueError('Nota fuera de rango')
    return n

def unpack(raw):
    out={}; total=0
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        for i in z.infolist():
            if i.is_dir():continue
            p=path(i.filename);total+=i.file_size
            if total>256*1024*1024 or len(out)>=4096 or p in out:raise ValueError('ZIP excede límites o contiene duplicados')
            out[p]=z.read(i)
    return out

class OpenInstrument:
    def __init__(self,name,raw,archive=None):
        self.files=unpack(raw) if name.lower().endswith('.dslibrary') else unpack(archive) if archive else {}
        if not name.lower().endswith('.dslibrary'): self.files[path(name)]=raw
        self.presets=[p for p in self.files if p.lower().endswith(('.sfz','.dspreset'))]
        if not self.presets:raise ValueError('No hay presets compatibles')
    def groups(self):return [dict(id=i,name=p,count=1) for i,p in enumerate(self.presets)]
    def zones(self,i,velocity):
        p=self.presets[i]; text=self.files[p].decode('utf-8-sig'); base=posixpath.dirname(p); rows=[]
        if p.lower().endswith('.sfz'):
            text=re.sub(r'//[^\n]*','',text)
            if '#' in re.sub(r'(?<=[A-Ga-g])#(?=-?\d)','',text):raise ValueError('Directivas SFZ no soportadas')
            scopes={}; default=''
            for m in re.finditer(r'<([^>]+)>([^<]*)',text):
                tag=m[1].lower(); body=m[2]; matches=list(re.finditer(r'\b([A-Za-z_][\w]*)\s*=\s*',body)); d={a[1].lower():body[a.end():matches[j+1].start() if j+1<len(matches) else len(body)].strip().strip('"') for j,a in enumerate(matches)}
                if tag=='control':
                    if set(d)-{'default_path'}:raise ValueError('Control SFZ no soportado')
                    default=d.get('default_path','');continue
                if tag not in ('global','master','group','region'):raise ValueError('Sección SFZ no soportada: '+tag)
                order=['global','master','group','region']; k=order.index(tag)
                for t in order[k:]:scopes.pop(t,None)
                scopes[tag]=d
                if tag=='region':
                    a={};[a.update(scopes.get(t,{})) for t in order];allowed={'sample','key','lokey','hikey','pitch_keycenter','lovel','hivel','loop_mode','loop_start','loop_end'}
                    if set(a)-allowed:raise ValueError('Opcodes no soportados: '+', '.join(sorted(set(a)-allowed)))
                    key=a.get('key'); mode=a.get('loop_mode','no_loop');
                    if mode not in ('no_loop','one_shot','loop_continuous','loop_sustain'):raise ValueError('Loop SFZ no soportado')
                    rows.append(dict(sample=path(posixpath.join(base,default.replace('\\','/'),a['sample'].replace('\\','/'))),root=note(a.get('pitch_keycenter',key or '60')),lo=note(a.get('lokey',key or '0')),hi=note(a.get('hikey',key or '127')),vl=int(a.get('lovel',0)),vh=int(a.get('hivel',127)),mode=1 if mode=='loop_continuous' else 2 if mode=='loop_sustain' else 0,ls=int(a.get('loop_start',0)),le=int(a.get('loop_end',-1))))
        else:
            if '<!DOCTYPE' in text.upper() or '<!ENTITY' in text.upper():raise ValueError('XML externo no permitido')
            root=ET.fromstring(text); groups=root.find('groups')
            if root.tag!='DecentSampler' or groups is None:raise ValueError('DSPRESET inválido')
            for g in groups.findall('group'):
                for a in g.findall('sample'):
                    d=groups.attrib|g.attrib|a.attrib; allowed={'name','path','rootNote','loNote','hiNote','loVel','hiVel','loopEnabled','loopStart','loopEnd','loopCrossfade','volume','pan','tuning','trigger'}
                    if set(d)-allowed:raise ValueError('Atributos no soportados: '+', '.join(sorted(set(d)-allowed)))
                    if d.get('trigger','attack')!='attack' or any(float(d.get(k,0))!=0 for k in ('pan','tuning','loopCrossfade')) or d.get('volume','0dB') not in ('0dB','0','0.0dB'):raise ValueError('Procesamiento DS avanzado no soportado')
                    rows.append(dict(sample=path(posixpath.join(base,d['path'].replace('\\','/'))),root=note(d.get('rootNote','60')),lo=note(d.get('loNote','0')),hi=note(d.get('hiNote','127')),vl=int(d.get('loVel',0)),vh=int(d.get('hiVel',127)),mode=2 if d.get('loopEnabled','false').lower()=='true' else 0,ls=int(d.get('loopStart',0)),le=int(d.get('loopEnd',-1))-1))
        for z in rows:
            if not 0<=z['vl']<=z['vh']<=127 or z['lo']>z['hi']:raise ValueError('Rango inválido')
        return [z for z in rows if z['vl']<=velocity<=z['vh']]
    def convert(self,i,velocity,count,sustain):
        if not 1<=velocity<=127 or not 1<=count<=16:raise ValueError('Parámetros inválidos')
        zones=sorted(self.zones(i,velocity),key=lambda z:z['lo'])
        if not zones or any(a['hi']+1!=b['lo'] for a,b in zip(zones,zones[1:])) or len({z['root'] for z in zones})!=len(zones) or [z['root'] for z in zones]!=sorted(z['root'] for z in zones):raise ValueError('Sin zonas, capas, huecos o raíces ambiguas')
        items=[]
        for z in zones:
            if not z['sample'].lower().endswith(('.wav','.flac')) or z['sample'] not in self.files:raise ValueError('Sample WAV/FLAC ausente: '+z['sample'])
            with sf.SoundFile(io.BytesIO(self.files[z['sample']])) as f:
                if f.frames>10_000_000 or not 400<=f.samplerate<=192000 or f.channels not in (1,2):raise ValueError('Audio fuera de límites')
                rate=f.samplerate;x=f.read(dtype='float64',always_2d=True).mean(1)
            if not len(x) or not np.isfinite(x).all():raise ValueError('Audio inválido')
            g=math.gcd(rate,22050);x=resample_poly(x,22050//g,rate//g);items.append((z['root'],x,z|{'rate':rate}))
        chosen=smart.select(items,count) if len(items)>count else items; budget=2*(81408//len(chosen));gain=28000/max(1e-9,max(np.max(np.abs(x)) for _,x,_ in chosen));data=bytearray();headers=bytearray();report=[]
        ranges=s.key_split([r for r,_,_ in chosen]) if len(chosen)<len(items) else [(0 if j==0 else z['lo'],127 if j==len(chosen)-1 else z['hi']) for j,(_,_,z) in enumerate(chosen)]
        for (r,x,z),(lo,hi) in zip(chosen,ranges):
            x=x[:budget].copy();ls=0;le=len(x)-1;mode=0;origin='none'
            if sustain and z['mode']:
                a=round(z['ls']*22050/z['rate']);b=round((z['le']+1)*22050/z['rate'])-1
                if 0<=a<b<len(x):ls,le,mode,origin=a,b,z['mode'],'original'
                elif len(x)>2500:x,ls,le,_=smart.loop(x,budget);mode=z['mode'];origin='generated'
                else:raise ValueError('Loop no cabe y sample demasiado corto')
            if not mode:x[-min(220,len(x)):]*=np.linspace(1,0,min(220,len(x)))
            pcm=np.clip(x*gain,-32768,32767).astype(np.int16);adp,st=s.ima_encode(pcm.tolist(),ls);headers+=struct.pack('<5I2h4B',len(data),len(pcm),ls,le,32768,r*16,*st,lo,hi,mode);data+=adp;report.append(dict(root=r,low=lo,high=hi,source=z['sample'],loop=origin,frames=len(pcm)))
        n=re.sub('[^A-Z0-9]','',posixpath.basename(self.presets[i]).split('.')[0].upper())[:8] or 'OPEN';h=(struct.pack('<IHBB8sII8x',0x504D5346,1,len(chosen),0,n.encode(),len(data),zlib.crc32(data))+headers).ljust(480,b'\0');validate.validate(h,data);return n,h,bytes(data),dict(velocity=velocity,zones=report,bytes=len(data),warning='Rango extendido MIDI 0–127; efectos y UI originales no reproducidos.')
