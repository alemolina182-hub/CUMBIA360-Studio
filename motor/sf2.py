# SPDX-License-Identifier: GPL-3.0-only
"""SF2 PCM16 subset; rejects ambiguous layers rather than silently mixing."""
import struct, json, zlib, re, math
import numpy as np
from scipy.signal import resample_poly
import smart, sampleio as s, validate

def chunks(b):
    p=0
    while p+8<=len(b):
        tag,n=struct.unpack_from('<4sI',b,p); p+=8
        if p+n>len(b): raise ValueError('RIFF truncado')
        yield tag,b[p:p+n];p+=n+(n&1)
    if p!=len(b): raise ValueError('RIFF inválido')
def records(b,fmt): return list(struct.iter_unpack(fmt,b))
def name(b): return b.split(b'\0')[0].decode('latin1')
class SF2:
    def __init__(self,raw):
        if raw[:4]!=b'RIFF' or raw[8:12]!=b'sfbk' or struct.unpack_from('<I',raw,4)[0]+8!=len(raw): raise ValueError('SF2 inválido')
        lists={v[:4]:dict(chunks(v[4:])) for t,v in chunks(raw[12:]) if t==b'LIST'}; p=lists[b'pdta']; self.pcm=np.frombuffer(lists[b'sdta'][b'smpl'],dtype='<i2'); self.ph=records(p[b'phdr'],'<20sHHHIII');self.pb=records(p[b'pbag'],'<HH');self.pg=records(p[b'pgen'],'<HH');self.ins=records(p[b'inst'],'<20sH');self.ib=records(p[b'ibag'],'<HH');self.ig=records(p[b'igen'],'<HH');self.sh=records(p[b'shdr'],'<20sIIIIIBbHH')
    def presets(self): return [dict(id=i,name=name(x[0]),program=x[1],bank=x[2]) for i,x in enumerate(self.ph[:-1])]
    def bags(self,heads,bags,gens,i,field,terminal):
        if not 0<=i<len(heads)-1: raise ValueError('Índice SF2 inválido')
        glob={}
        for j in range(heads[i][field],heads[i+1][field]):
            g=dict(gens[bags[j][0]:bags[j+1][0]])
            if terminal not in g:
                if j!=heads[i][field]: raise ValueError('Zona global fuera de orden')
                glob=g;continue
            yield glob|g
    def zones(self,i,velocity):
        out=[]
        for p in self.bags(self.ph,self.pb,self.pg,i,3,41):
            for g in self.bags(self.ins,self.ib,self.ig,p[41],1,53):
                def rng(op):
                    a,b=p.get(op,32512),g.get(op,32512);return max(a&255,b&255),min(a>>8,b>>8)
                lo,hi=rng(43);vl,vh=rng(44)
                if lo>hi or not vl<=velocity<=vh:continue
                idx=g[53]; sh=self.sh[idx]; root=g.get(58,sh[6]);
                if idx>=len(self.sh)-1 or sh[9]!=1 or root>127: raise ValueError('Solo samples mono PCM16 con raíz válida')
                if any(op in p or op in g for op in (0,1,2,3,4,12,45,50,51,52,56,57)): raise ValueError('Offsets, afinación o grupos exclusivos no soportados')
                if sh[7]!=0: raise ValueError('Corrección de pitch no soportada')
                a,b,ls,le,rate=sh[1:6]
                if not 0<=a<b<=len(self.pcm) or not 400<=rate<=192000:raise ValueError('Sample inválido')
                out.append(dict(root=root,lo=lo,hi=hi,vl=vl,vh=vh,a=a,b=b,ls=ls-a,le=le-a,rate=rate,mode=g.get(54,0)&3,sample=name(sh[0])))
        return out
    def convert(self,i,velocity,count,sustain):
        zones=self.zones(i,velocity)
        if not zones:raise ValueError('Sin zonas para velocity')
        zones.sort(key=lambda z:z['lo']);
        if any(a['hi']>=b['lo'] for a,b in zip(zones,zones[1:])) or len({z['root'] for z in zones})!=len(zones):raise ValueError('Capas simultáneas o raíces repetidas no soportadas')
        if any(a['hi']+1!=b['lo'] for a,b in zip(zones,zones[1:])):raise ValueError('Huecos de teclado no soportados')
        items=[]
        for z in zones:
            g=math.gcd(z['rate'],22050);x=resample_poly(self.pcm[z['a']:z['b']].astype(float)/32768,22050//g,z['rate']//g);items.append((z['root'],x,z))
        if [z['root'] for z in zones]!=sorted(z['root'] for z in zones):raise ValueError('Raíces no monotónicas')
        items.sort(key=lambda x:x[0]);chosen=smart.select(items,min(count,len(items))) if len(items)>count else items
        budget=2*(81408//len(chosen)); peak=max(np.max(np.abs(x)) for _,x,_ in chosen);gain=28000/max(peak,1e-9);data=bytearray();headers=bytearray();report=[]
        ranges=s.key_split([x[0] for x in chosen]) if len(chosen)<len(items) else [(0 if j==0 else z['lo'],127 if j==len(chosen)-1 else z['hi']) for j,(_,_,z) in enumerate(chosen)]
        for (root,x,z),(lo,hi) in zip(chosen,ranges):
            x=x[:budget].copy();ls=0;le=len(x)-1;mode=0;origin='none'
            if sustain and z['mode'] in (1,3):
                a=round(z['ls']*22050/z['rate']);b=round(z['le']*22050/z['rate'])-1
                if 0<=a<b<len(x):ls,le,mode,origin=a,b,2 if z['mode']==3 else 1,'original'
                elif len(x)>2500:x,ls,le,_=smart.loop(x,budget);mode=2;origin='generated'
            if not mode and len(x)>1:x[-min(220,len(x)):]*=np.linspace(1,0,min(220,len(x)))
            pcm=np.clip(x*gain,-32768,32767).astype(np.int16);adp,st=s.ima_encode(pcm.tolist(),ls);headers+=struct.pack('<5I2h4B',len(data),len(pcm),ls,le,32768,root*16,*st,lo,hi,mode);data+=adp;report.append(dict(root=root,low=lo,high=hi,source=z['sample'],loop=origin,frames=len(pcm)))
        n=re.sub('[^A-Z0-9]','',self.presets()[i]['name'].upper())[:8] or 'SF2';h=(struct.pack('<IHBB8sII8x',0x504D5346,1,len(chosen),0,n.encode(),len(data),zlib.crc32(data))+headers).ljust(480,b'\0');validate.validate(h,data);return n,h,bytes(data),dict(velocity=velocity,preset=self.presets()[i],zones=report,bytes=len(data),warning='Rango extendido a MIDI 0–127; moduladores, envolventes y filtros SF2 no reproducidos.')
