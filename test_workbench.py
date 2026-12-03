from server import process
from pathlib import Path
import tempfile, shutil, sys

def main():
 source=Path(sys.argv[1])
 for name in ['Banjo','Harmonica','Fantasy','TROMPETA 2']:
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/(name+'.nki');shutil.copy(source/p.name,p)
   m=process(p,'inspect'); print(name,m['kind'],flush=True)
   group=next((g['id'] for g in m.get('groups',[]) if g['name']=='Trumpet Soft'),None)
   r=process(p,'convert',group=group,sustain=name!='Banjo',archive=source/'TROMPETA 2 Samples.rar' if group is not None else None);print(name,'PASS',r['report']['bytes'],flush=True)
if __name__=="__main__": main()
