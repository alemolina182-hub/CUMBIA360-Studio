"""Isolated native inspection; only explicitly selected discovered plugins."""
import subprocess, os
from pathlib import Path
from vstscan import scan
ROOT=Path(__file__).resolve().parent

def executable():
    name='c360_native.exe' if os.name=='nt' else 'c360_native'
    for p in (ROOT/'native'/name,ROOT/'native/build-sdk/Release'/name,ROOT/'native/build-sdk'/name,ROOT/'native/build/Release'/name,ROOT/'native/build'/name):
        if p.is_file(): return p
    raise ValueError('Compile el motor nativo primero')

def invoke(args,timeout=15,exe=None,input_data=None):
    try:
        r=subprocess.run([str(exe or executable()),*args],input=input_data if input_data is not None else b"",capture_output=True,timeout=timeout,check=False)
    except subprocess.TimeoutExpired as e: raise ValueError('Tiempo de inspección agotado') from e
    except OSError as e: raise ValueError('No se pudo iniciar el motor') from e
    if r.returncode: raise ValueError(f'Motor terminó con código {r.returncode}: '+r.stderr.decode('utf-8','replace')[:500])
    lines=r.stdout.decode('utf-8','replace').splitlines()
    if not lines or len(lines)>4097: raise ValueError('Respuesta nativa inválida')
    return lines

def status():
    try:
        lines=invoke(['--status']); mode=lines[0].split('\t')
        if len(lines)!=1 or mode not in (['C360/1','SDK'],['C360/1','CORE_ONLY']): raise ValueError('Protocolo inválido')
        return {'mode':mode[1]}
    except ValueError as e: return {'mode':'UNAVAILABLE','detail':str(e)}

def inspect(path):
    if not isinstance(path,str): raise ValueError('Ruta inválida')
    allowed={str(Path(p['path']).resolve()) for p in scan()['plugins']}
    p=str(Path(path).resolve())
    if p not in allowed: raise ValueError('Plugin no encontrado en directorios estándar')
    lines=invoke(['--inspect',p])
    if lines[0]!='C360/1\tCLASSES': raise ValueError('Protocolo inválido')
    classes=[]
    for line in lines[1:]:
        fields=line.split('\t')
        if len(fields)!=3: raise ValueError('Clase inválida')
        cid,name,category=fields
        classes.append(dict(cid=cid,name=name,category=category,instrument_or_effect=category=='Audio Module Class'))
    return {'classes':classes}

def probe(path,cid):
    import re
    if not isinstance(cid,str) or not re.fullmatch(r'[0-9a-fA-F]{32}',cid): raise ValueError('CID inválido')
    classes=inspect(path)['classes']
    if not any(c['cid']==cid and c['instrument_or_effect'] for c in classes): raise ValueError('Clase de audio no encontrada')
    lines=invoke(['--probe',str(Path(path).resolve()),cid],timeout=30)
    if len(lines)!=2 or lines[0]!='C360/1\tPROBE': raise ValueError('Protocolo inválido')
    try:
        counts=list(map(int,lines[1].split('\t')))
        if len(counts)!=3 or any(n<0 or n>4096 for n in counts): raise ValueError()
    except ValueError: raise ValueError('Buses inválidos')
    return dict(lifecycle='completed',audio_inputs=counts[0],audio_outputs=counts[1],event_inputs=counts[2],instance='released',audio_rendered=False)
