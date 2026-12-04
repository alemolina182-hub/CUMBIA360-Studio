#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
import argparse, json, math, struct, zlib
from pathlib import Path
import sampleio as s
import hq
import numpy as np

def prepare(path, trim=False, normalize=False, floating=False):
    raw=path.read_bytes(); chunks=s.wav_chunks(raw)
    tag,ch,sr,bits=s.wav_format(raw,chunks)
    if not (1<=ch<=32 and 1<=sr<=384000 and ((tag==1 and bits in (8,16,24,32)) or (tag==3 and bits in (32,64)))): raise ValueError('Unsupported WAV format')
    off,n=chunks.get(b'data',(0,0))
    if not n or off+n>len(raw) or n%(ch*(bits//8)): raise ValueError('Missing or truncated audio')
    sr,x=s.read_any_wav(path)
    if not x or not all(math.isfinite(v) for v in x): raise ValueError('Empty or non-finite audio')
    peak=max(map(abs,x)); original=len(x)
    if peak==0: raise ValueError('Silent audio after mono mix')
    if trim:
        active=[i for i,v in enumerate(x) if abs(v)>=peak*0.001]
        x=x[max(0,active[0]-round(sr*.002)):min(len(x),active[-1]+1+round(sr*.01))]
    x=hq.resample(x,sr,s.SLOT_RATE).tolist()
    if not x: raise ValueError('Audio too short')
    if not max(map(abs,x)): raise ValueError("Silent resampled audio")
    peak_before=max(map(abs,x))
    if normalize:
        gain=10**(-1/20)/max(map(abs,x)); x=[v*gain for v in x]
    pcm=[max(-32768,min(32767,round(v*32768))) for v in x]
    return (np.asarray(x,dtype=float)*32768 if floating else pcm),dict(file=path.name,rate=sr,channels=ch,bits=bits,input_frames=original,output_frames=len(pcm),adpcm_bytes=(len(pcm)+1)//2,input_peak=peak,pre_gain_peak=peak_before,clipped_frames=sum(v>=1 or v< -1 for v in x))

def build(name,paths,trim=False,normalize=False,optimize=False,preview_dir=None):
    if not 1<=len(paths)<=16: raise ValueError('1..16 WAV files per bank')
    zones=[]; report=[]
    for i,p in enumerate(paths):
        pcm,r=prepare(p,trim,normalize); root=36+i
        zones.append((pcm,root,root,root)); report.append(dict(r,zone=i+1,root=root))
    if optimize:
        optimized=hq.optimize([z[0] for z in zones]); zones=[(x,*z[1:]) for x,z in zip(optimized,zones)]
    for i,(pcm,*_) in enumerate(zones):
        report[i]["removed_tail_frames"]=report[i]["output_frames"]-len(pcm)
        report[i]["output_frames"]=len(pcm); report[i]["adpcm_bytes"]=(len(pcm)+1)//2
    hdr,data=s.user_slot(name,zones)
    if preview_dir is not None:
        preview_dir.mkdir(parents=True,exist_ok=True)
        for i,(pcm,*_) in enumerate(zones):
            adp,_=s.ima_encode(pcm,0); hq.preview(preview_dir/f"{i+1:02d}_pcm.wav",pcm); hq.preview(preview_dir/f"{i+1:02d}_adpcm.wav",hq.decode(adp,len(pcm)))
    assert len(hdr)==480 and struct.unpack_from('<I',hdr,20)[0]==zlib.crc32(data)
    return hdr,data,dict(name=name,capacity=s.SLOT_MAX_DATA,used=len(data),zones=report)

def main():
    p=argparse.ArgumentParser(); p.add_argument('name'); p.add_argument('output',type=Path); p.add_argument('wav',nargs='+',type=Path); p.add_argument('--trim',action='store_true'); p.add_argument('--normalize',action='store_true'); p.add_argument('--optimize',action='store_true'); p.add_argument('--preview-dir',type=Path); a=p.parse_args()
    try: h,d,r=build(a.name,a.wav,a.trim,a.normalize,a.optimize,a.preview_dir)
    except (ValueError,OSError,struct.error) as e: p.error(str(e))
    for ext,content in [('.hdr',h),('.bin',d),('.json',json.dumps(r,indent=2).encode())]: a.output.with_suffix(ext).write_bytes(content)
    print(json.dumps(r,indent=2))
if __name__=='__main__': main()
