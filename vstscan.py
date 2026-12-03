"""Discovery only: never loads or executes plugin binaries."""
import os, sys, json, argparse
from pathlib import Path

def default_roots():
    if sys.platform=='win32':
        return [Path(os.environ.get('CommonProgramFiles',r'C:\Program Files\Common Files'))/'VST3',Path(os.environ.get('LOCALAPPDATA',str(Path.home()/'AppData/Local')))/'Programs/Common/VST3']
    if sys.platform=='darwin': return [Path('/Library/Audio/Plug-Ins/VST3'),Path.home()/'Library/Audio/Plug-Ins/VST3']
    return [Path('/usr/lib/vst3'),Path('/usr/local/lib/vst3'),Path.home()/'.vst3']

def describe(p):
    result=dict(name=p.stem,path=str(p),kind='bundle' if p.is_dir() else 'file',status='discovered',classes=[],vendor=None)
    info=p/'Contents/Resources/moduleinfo.json'
    if p.is_dir() and info.is_file():
        try:
            if info.stat().st_size>1024*1024: raise ValueError('metadata too large')
            m=json.loads(info.read_text(encoding='utf-8-sig'))
            result['vendor']=m.get('Factory Info',{}).get('Vendor')
            result['classes']=[{k:c.get(k) for k in ('CID','Name','Category','Sub Categories')} for c in m.get('Classes',[]) if isinstance(c,dict)]
        except (OSError,ValueError,TypeError,AttributeError): result['metadata_warning']='Metadata unreadable'
    return result

def scan(roots=None):
    roots=default_roots() if roots is None else [Path(r).expanduser() for r in roots]
    found={}; errors=[]; visited=0; truncated=False
    for root in roots:
        if not root.is_dir(): continue
        for folder,dirs,files in os.walk(root,followlinks=False,onerror=lambda e:errors.append(str(e))):
            visited+=1
            if visited>20000: truncated=True; break
            for name in sorted(dirs+files):
                if not name.lower().endswith('.vst3'): continue
                p=Path(folder)/name
                if name in dirs: dirs.remove(name)
                try:
                    key=os.path.normcase(str(p.resolve()))
                    if key not in found: found[key]=describe(p)
                except OSError as e: errors.append(str(e))
            if len(found)>=2000: truncated=True; break
        if truncated: break
    return dict(roots=[str(r) for r in roots],plugins=sorted(found.values(),key=lambda p:(p['name'].casefold(),p['path'])),errors=errors,truncated=truncated)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',action='append');a=p.parse_args();print(json.dumps(scan(a.root),indent=2,ensure_ascii=False))
