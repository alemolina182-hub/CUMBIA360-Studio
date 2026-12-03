'''Decode only selected zones from one explicitly chosen group. No automatic articulation guessing.'''
import argparse,json
from pathlib import Path
from mapper import parse
from ncw import write_wav

def run(nki,samples,out,group,velocity=100):
 m=parse(nki.read_bytes(),velocity); zs=[z for z in m['selected'] if z['group']==group];
 if not zs: raise ValueError('No matching zones')
 index={}
 for p in samples.rglob('*'):
  if p.is_file() and p.suffix.lower()=='.ncw':index.setdefault(p.name.casefold(),[]).append(p)
 out.mkdir(parents=True,exist_ok=True);done={}
 for z in zs:
  name=Path(z['sample'].replace('\\','/')).name; matches=index.get(name.casefold(),[])
  if len(matches)!=1:raise ValueError('Missing or ambiguous sample: '+name)
  if name not in done:
   dest=out/(Path(name).stem+'.wav');write_wav(matches[0],dest);done[name]=dest.name
  z['wav']=done[name]
 (out/'mapping.json').write_text(json.dumps(dict(velocity=velocity,group=m['groups'][group],zones=zs),indent=2))
 print(len(zs),'zones;',len(done),'WAV files')
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('nki',type=Path);a.add_argument('samples',type=Path);a.add_argument('output',type=Path);a.add_argument('--group',type=int,required=True);a.add_argument('--velocity',type=int,default=100);v=a.parse_args();run(v.nki,v.samples,v.output,v.group,v.velocity)
