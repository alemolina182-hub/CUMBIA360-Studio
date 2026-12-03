"""Isolated VST3 parameter inspection and SDK preset persistence."""
import base64, math, tempfile, os
from pathlib import Path
from native_bridge import inspect, invoke
from preset_manager import preset_info, api as presets

def preset_bytes(req,cid):
    if not req.get('preset_id'): return None
    raw=base64.b64decode(presets({'action':'download','id':req['preset_id']})['data'],validate=True)
    if preset_info(raw)['cid']!=cid.upper(): raise ValueError('Preset incompatible con CID')
    return raw

def state(req):
    path,cid=req.get('path'),req.get('cid')
    if not any(c['cid']==cid and c['instrument_or_effect'] for c in inspect(path)['classes']): raise ValueError('Invalid plugin class')
    raw=preset_bytes(req,cid)
    with tempfile.TemporaryDirectory() as tmp:
        inp=Path(tmp)/'input.vstpreset';out=Path(tmp)/'output.vstpreset'
        if raw: inp.write_bytes(raw)
        window=req['action']=='plugin_window'
        if window and os.name!='nt': raise ValueError('Editor nativo disponible experimentalmente en Windows')
        save=window or req['action']=='save_plugin_state'
        edits=req.get('edits',[])
        if not isinstance(edits,list) or len(edits)>4096 or (edits and not save): raise ValueError('Edits require saving a new preset')
        seen=set(); rows=[]
        for e in edits:
            i,v=e['id'],e['value']
            if type(i)!=int or not 0<=i<=4294967295 or i in seen or type(v) not in (int,float) or not math.isfinite(v) or not 0<=v<=1: raise ValueError('Invalid edit')
            seen.add(i);rows.append(f'{i} {v}\n')
        lines=invoke(['--plugin-window' if window else '--plugin-state',str(Path(path).resolve()),cid,str(inp) if raw else '',str(out) if save else ''],timeout=1800 if window else 60,input_data="".join(rows).encode())
        if lines[0]!='C360/1\tPARAMETERS': raise ValueError('Invalid parameter response')
        params=[]
        for line in lines[1:]:
            i,title,value,flags,steps=line.split('\t');v=float(value)
            if not math.isfinite(v) or not 0<=v<=1: raise ValueError('Invalid normalized value')
            params.append(dict(id=int(i),title=title,value=v,flags=int(flags),steps=int(steps)))
        result={'parameters':params,'restored':raw is not None}
        if save:
            data=out.read_bytes();preset_info(data)
            result.update(presets(dict(action='import_preset',name=req['name'],data=base64.b64encode(data).decode())))
        return result
