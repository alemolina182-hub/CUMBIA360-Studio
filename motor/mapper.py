'''Kontakt container reader subset, adapted from ConvertWithMoss by Jürgen Moßgraber (2019–2026), LGPL-3.0. No decryption.''' 
import struct,json,argparse
from pathlib import Path
class Reader:
 def __init__(self,b): self.b=b;self.p=0
 def take(self,n):
  if n<0 or self.p+n>len(self.b): raise ValueError('truncated data')
  v=self.b[self.p:self.p+n];self.p+=n;return v
 def num(self,f): return struct.unpack('<'+f,self.take(struct.calcsize('<'+f)))[0]
 def block(self,f='I'): return self.take(self.num(f)-(8 if f=='Q' else 0))
 def text(self): return self.take(self.num('I')*2).decode('utf-16le').rstrip('\0')
 def left(self): return len(self.b)-self.p

def fastlz(b,n):
 if not 0<n<=64*1024*1024: raise ValueError('size limit')
 r=Reader(b); c=r.num('B');level=(c>>5)+1;c&=31;out=bytearray()
 if level not in (1,2): raise ValueError('unsupported compression')
 while True:
  if c<32: out.extend(r.take(c+1))
  else:
   length=(c>>5)-1;off=(c&31)<<8
   if length==6:
    x=r.num('B');length+=x
    while level==2 and x==255: x=r.num('B');length+=x
   x=r.num('B');dist=off+x+1
   if level==2 and x==255 and off==7936: dist=8192+(r.num('B')<<8)+r.num('B')
   if dist>len(out) or len(out)+length+3>n: raise ValueError('invalid compressed stream')
   for _ in range(length+3): out.append(out[-dist])
  if len(out)>n: raise ValueError('size mismatch')
  if not r.left(): break
  c=r.num('B')
 if len(out)!=n: raise ValueError('size mismatch')
 return bytes(out)

def stack(r,found):
 q=Reader(r.block('Q'));domain=q.take(4);t=q.num('I');v=q.num('I')
 if v!=1: raise ValueError('chunk version')
 if t!=1: stack(q,found)
 found.append((t,q.take(q.left())))
def item(r,found):
 q=Reader(r.block('Q'))
 if q.num('I')!=1 or q.take(4)!=b'hsin': raise ValueError('not HSIN')
 q.take(24);stack(q,found);q.num('I');count=q.num('I')
 for _ in range(count): q.take(12);item(q,found)
 if q.left(): raise ValueError('trailing item bytes')
def collect(b):
 found=[];item(Reader(b),found)
 for t,d in found:
  if t==106:
   r=Reader(d);r.num('I');mode=r.num('I')
   if mode==1:
    r.num('I');pids=[r.text() for _ in range(r.num('I'))]
    if any(p.strip() for p in pids): raise ValueError('licensed/protected container: '+str(pids))
  if t==115:
   r=Reader(d);r.num('I');compressed=r.num('B')
   if compressed:
    n=r.num('I');raw=fastlz(r.block(),n)
   else: raw=r.take(r.left())
   found.extend(collect(raw))
 return found

def structure(r):
 if r.num('B')!=1: raise ValueError('unsupported unstructured object')
 v=r.num('H');r.block();pub=r.block();children=chunks(r.block());return v,pub,children

def chunks(b):
 r=Reader(b);out=[]
 while r.left():
  t=r.num('H');d=r.block();out.append((t,d))
 return out

def walk(b):
 for t,d in chunks(b):
  yield t,d
  if t in (3,0x28,0x29): yield from walk_children(structure(Reader(d))[2])
def walk_children(cs):
 for t,d in cs:
  yield t,d
  if t in (3,0x28,0x29): yield from walk_children(structure(Reader(d))[2])

def files(d,t):
 r=Reader(d);v=r.num('H') if t==0x4b else 1
 def path():
  s=''
  for _ in range(r.num('I')):
   k=r.num('B')
   if k==0:s+=r.take(2).decode('ascii').strip()+':/'
   elif k==1:s+=r.text()+':/'
   elif k==2:s+=r.text()+'/'
   elif k==3:s+='../'
   elif k in (4,8,9):s+=r.text()
   elif k!=6:raise ValueError('path segment '+str(k))
  return s
 if v==3:
  n=r.num('I');r.take(8);a=[]
  for _ in range(n-1):a.append(path());r.take(32)
  return a
 if v not in (1,2):raise ValueError('file list version')
 for _ in range(r.num('I')):path()
 return [path() for _ in range(r.num('I'))]

def parse(b,velocity=100):
 found=collect(b);presets=[d for t,d in found if t==109]
 if len(presets)!=1:raise ValueError('expected one readable preset')
 r=Reader(presets[0]);r.num('I');r.num('I');
 if r.num('I')!=1:raise ValueError('dictionary count')
 n=r.num('I');r.num('I');cs=list(walk(r.take(n)))
 fl=[(t,d) for t,d in cs if t in (0x3d,0x4b)];names=files(fl[0][1],fl[0][0]);return parse_zones(cs,names,velocity)

def parse_zones(cs,names,velocity):
 zones=[];groups=[]
 for t,d in cs:
  if t==0x33:
   q=Reader(d)
   for i in range(q.num('I')):
    v,pub,_=structure(q);g=Reader(pub);name=g.text();g.take(12);tracking=g.num('B');reverse=g.num('B');release=g.num('B');groups.append(dict(id=i,name=name,key_tracking=bool(tracking),reverse=bool(reverse),release_trigger=bool(release)))
 for t,d in cs:
  if t!=0x34:continue
  r=Reader(d)
  for _ in range(r.num('I')):
   g=r.num('I');v,pub,children=structure(r)
   if not 0x93<=v<=0x9c:raise ValueError('zone version')
   start,end,_,vl,vh,kl,kh,fl,fh,fkl,fkh,root,vol,pan,tune=struct.unpack_from('<III9Hfff',pub)
   idx=struct.unpack_from('<I',pub,48 if v>=0x9a else 42)[0]
   if not (0<=vl<=vh<=127 and 0<=kl<=kh<=127 and 0<=root<=127 and idx<len(names)):raise ValueError('invalid zone')
   zones.append(dict(group=g,root=root,key_low=kl,key_high=kh,velocity_low=vl,velocity_high=vh,sample=names[idx],start=start,end=end,volume=vol,pan=pan,tune=tune,loop_metadata_present=any(t==0x39 for t,d in children)))
 return dict(velocity=velocity,groups=groups,zones=zones,selected=[z for z in zones if z['velocity_low']<=velocity<=z['velocity_high']])
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('nki',type=Path);a.add_argument('output',type=Path);a.add_argument('--velocity',type=int,default=100);args=a.parse_args();
 if not 1<=args.velocity<=127:a.error('velocity 1–127')
 result=parse(args.nki.read_bytes(),args.velocity);args.output.write_text(json.dumps(result,indent=2));print(len(result['zones']),len(result['selected']))
