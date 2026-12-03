# SPDX-License-Identifier: GPL-3.0-only
"""Experimental embedded PCM NKI converter; no Kontakt zone parser yet."""
import argparse, struct, zlib, json, math
from pathlib import Path
import numpy as np
from scipy.signal import resample_poly
import sampleio as s

def convert(path,out,sustain):
 b=path.read_bytes(); p=0; zones=[]; report=[]; waves=[]
 while (p:=b.find(b'RIFF',p))>=0:
  n=struct.unpack_from('<I',b,p+4)[0]+8; w=b[p:p+n]; p+=4
  if w[8:12]!=b'WAVE' or len(w)!=n: continue
  c=s.wav_chunks(w); tag,ch,sr,bits=s.wav_format(w,c)
  if (tag,bits)!=(1,16): raise ValueError('Unsupported PCM')
  o,n=c[b'data']; x=np.frombuffer(w[o:o+n],'<i2').reshape(-1,ch).mean(1)/32768
  hz=s.detect_hz(x.tolist(),sr); root=round(s.hz_to_midi(hz)); meta=c.get(b'smpl')
  if meta: root=struct.unpack_from('<I',w,meta[0]+12)[0]
  g=math.gcd(sr,s.SLOT_RATE); x=resample_poly(x,s.SLOT_RATE//g,sr//g); waves.append((root,x,hz)); p+=len(w)-4
 if not waves: raise ValueError('No embedded WAV; external NKI not supported')
 if len(waves)>16 or len(set(r for r,_,_ in waves))!=len(waves): raise ValueError('Ambiguous zones')
 waves.sort(key=lambda t:t[0]); budget=2*(s.SLOT_MAX_DATA//len(waves)); data=bytearray(); zb=bytearray()
 for (root,x,hz),(lo,hi) in zip(waves,s.key_split([r for r,_,_ in waves])):
  start=max(0,s.onset(x.tolist())-110); x=x[start:start+budget].copy(); ls=0; le=len(x)-1; mode=0
  if sustain:
   # Match waveform at a stable late point; short crossfade into loop start.
   ls=int(len(x)*.45); fade=min(220,ls//4); target=x[ls:ls+fade]; candidates=range(int(len(x)*.80),len(x)-fade)
   end=min(candidates,key=lambda j:np.mean((x[j:j+fade]-target)**2)); x=x[:end+fade]; a=np.linspace(0,1,fade); x[-fade:]=x[-fade:]*(1-a)+target*a; ls+=fade; le=len(x)-1; mode=2
  else:
   fade=min(441,len(x)); x[-fade:]*=np.linspace(1,0,fade)
  # Common gain, retaining relative dynamics across zones.
  gain=30000/max(np.max(np.abs(y)) for _,y,_ in waves); pcm=np.clip(x*gain,-32768,32767).astype(np.int16).tolist(); adp,st=s.ima_encode(pcm,ls)
  zb+=struct.pack('<5I2h4B',len(data),len(pcm),ls,le,32768,root*16,st[0],st[1],lo,hi,mode); data+=adp
  report.append(dict(root=root,detected_midi=round(s.hz_to_midi(hz),3),low=lo,high=hi,frames=len(pcm),loop_start=ls,loop_end=le,loop_mode=mode))
 name=path.stem.upper()[:8].encode('ascii'); hdr=(struct.pack('<IHBB8sII8x',0x504D5346,1,len(waves),0,name,len(data),zlib.crc32(data))+zb).ljust(480,b'\0'); assert len(data)<=s.SLOT_MAX_DATA
 out.mkdir(exist_ok=True,parents=True); (out/(path.stem+'.hdr')).write_bytes(hdr); (out/(path.stem+'.bin')).write_bytes(data); (out/(path.stem+'.json')).write_text(json.dumps(dict(source=path.name,bytes=len(data),velocity_verified=False,zones=report),indent=2)); print(path.name,len(data),[r['root'] for r in report])
if __name__=='__main__':
 p=argparse.ArgumentParser(); p.add_argument('input',type=Path); p.add_argument('output',type=Path); p.add_argument('--sustain',action='store_true'); a=p.parse_args(); convert(a.input,a.output,a.sustain)
