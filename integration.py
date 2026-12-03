"""Export completed AutoSampler layers to L91 and optionally the local library."""
import argparse, base64, json, re, sys, tempfile, unicodedata
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/'motor'))
import smart, validate, bank
from articulation import select_layer, compare
from multisampling import digest

def export(folder,out,name,articulation='normal',velocity=100,count=6,policy='auto',save=False,family='Otros',selection='nearest'):
    folder,out=Path(folder),Path(out)
    if not 1<=velocity<=127 or not 1<=count<=16: raise ValueError('Invalid velocity/count')
    if selection not in ('nearest','spectral'): raise ValueError('Invalid selection')
    layer=select_layer(folder,articulation,velocity)
    distances=compare(folder,articulation) if selection=='spectral' else []
    if distances:
        values=sorted({r[k] for r in distances for k in ('a','b')})
        # Spectral medoid, with proximity as tie breaker.
        chosen=min(values,key=lambda v:(sum(r['mean_spectral_distance'] for r in distances if v in (r['a'],r['b'])),abs(v-velocity),v))
        layer=select_layer(folder,articulation,chosen)
    mapping=json.loads((layer/'mapping.json').read_text())
    if not mapping['zones']: raise ValueError('Empty mapping')
    for z in mapping['zones']:
        if Path(z['wav']).name!=z['wav'] or not (layer/z['wav']).is_file(): raise ValueError('Invalid sample path')
        if z.get('sha256') and digest(layer/z['wav'])!=z['sha256']: raise ValueError('Sample SHA256 mismatch; resume capture')
    short=re.sub('[^A-Z0-9]','',unicodedata.normalize('NFKD',name).upper())[:8] or 'C360'
    if out.exists(): raise ValueError('Output already exists')
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        work=Path(tmp)/'result'; smart.run(layer,work,count,policy=policy,adaptive=True)
        h=bytearray((work/'TROMPETA.hdr').read_bytes()); d=(work/'TROMPETA.bin').read_bytes(); h[8:16]=short.encode().ljust(8,b'\0'); validate.validate(h,d)
        report=json.loads((work/'report.json').read_text()); report.update(name=name,articulation=articulation,target_velocity=velocity,selection=selection,spectral_distances=distances,selected_velocity=mapping["velocity"],family=family,capacity_bytes=81408,utilization_pct=100*len(d)/81408,loop_count=sum(z["mode"]!=0 for z in report["zones"]))
        (work/'TROMPETA.hdr').unlink(); (work/'TROMPETA.bin').unlink(); (work/(short+'.hdr')).write_bytes(h); (work/(short+'.bin')).write_bytes(d)
        if save:
            result=bank.run(dict(action='add',name=name,family=family,hdr=base64.b64encode(h).decode(),bin=base64.b64encode(d).decode(),metadata=dict(source='AutoSampler',articulation=articulation,velocity=mapping['velocity'],policy=policy)))
            report['library']=result
            raw=bank.run(dict(action='portable_export',kind='inst',selection=result['id']))['file']; (work/(short+'.c360inst')).write_bytes(base64.b64decode(raw))
        (work/'report.json').write_text(json.dumps(report,indent=2)); work.rename(out)
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('folder'); p.add_argument('out'); p.add_argument('--name',required=True); p.add_argument('--articulation',default='normal'); p.add_argument('--velocity',type=int,default=100); p.add_argument('--count',type=int,default=6); p.add_argument('--policy',choices=['auto','oneshot','sustain'],default='auto'); p.add_argument('--selection',choices=['nearest','spectral'],default='nearest'); p.add_argument('--save',action='store_true'); p.add_argument('--family',default='Otros'); a=p.parse_args(); print(json.dumps(export(**vars(a)),indent=2))
