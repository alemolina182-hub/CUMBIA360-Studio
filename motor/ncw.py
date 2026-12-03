'''Experimental NCW PCM decoder, adapted from ConvertWithMoss NcwFile.java.
Original: Jürgen Moßgraber (2019–2026), LGPL-3.0. Adaptation under LGPL-3.0.
Supports integer mono/stereo NCW 0x130/0x131; rejects float and unknown flags.
'''
import struct, pathlib, wave
import numpy as np

def decode(path):
 b=pathlib.Path(path).read_bytes(); magic,ver,ch,bits,rate,n,table,data,size=struct.unpack_from('<IIHHIIIII',b)
 if magic!=0xd69ea801 or ver not in (0x130,0x131) or ch not in (1,2) or bits not in (16,24) or not 0<n<=rate*600: raise ValueError('unsupported header')
 if not 120<=table<data<=len(b) or (data-table)%4: raise ValueError('invalid table')
 offsets=struct.unpack_from('<'+'I'*((data-table)//4),b,table)
 if offsets[0]!=0 or offsets[-1]!=len(b)-data or len(offsets)-1!=(n+511)//512: raise ValueError('invalid offsets')
 out=np.empty((n,ch),np.int32)
 for i,(a,z) in enumerate(zip(offsets,offsets[1:])):
  p=data+a; end=data+z; cols=[]; mid=False
  for c in range(ch):
   m,base,k,flags=struct.unpack_from('<IihH',b,p);p+=16
   if m!=0x3e9a0c16 or flags not in (0,1) or abs(k)>32: raise ValueError('unsupported block')
   mid|=bool(flags); width=abs(k) or bits; length=64*width
   if p+length>end: raise ValueError('truncated block')
   packed=int.from_bytes(b[p:p+length],'little');p+=length; mask=(1<<width)-1; sign=1<<(width-1)
   vals=[]
   for j in range(512):
    v=packed&mask;packed>>=width;vals.append((v^sign)-sign)
   v=np.array(vals,dtype=np.int64)
   if k>0:v=np.r_[base,base+np.cumsum(v[:-1])]
   cols.append(v)
  if p!=end:raise ValueError('block size mismatch')
  if mid:
   if ch!=2:raise ValueError('invalid mid side')
   cols=[cols[0]+cols[1],cols[0]-cols[1]]
  length=min(512,n-i*512);out[i*512:i*512+length]=np.stack(cols,axis=1)[:length]
 if np.any(out<-(1<<(bits-1))) or np.any(out>=(1<<(bits-1))):raise ValueError('PCM overflow')
 return rate,bits,out

def write_wav(src,dst):
 rate,bits,x=decode(src)
 with wave.open(str(dst),'wb') as w:
  w.setparams((x.shape[1],bits//8,rate,0,'NONE','not compressed'))
  w.writeframes(x.astype('<i2').tobytes() if bits==16 else x.astype('<i4').view(np.uint8).reshape(-1,4)[:,:3].tobytes())
if __name__=='__main__':
 import sys
 write_wav(*sys.argv[1:])
