import json, tempfile, sys, base64, subprocess, re
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'motor'))
import mapper, bridge, smart, convert, validate
import bank, sf2, openformats, multi

def process(nki, action, velocity=100, group=None, count=6, sustain=True, archive=None):
    if not 1<=velocity<=127 or not 1<=count<=16: raise ValueError('Velocity o cantidad fuera de rango')
    raw=nki.read_bytes(); embedded=b'RIFF' in raw and b'WAVE' in raw
    if action=='inspect':
        if embedded: return dict(kind='embedded',warning='Velocity y cantidad no verificables; se conservan todas las zonas WAV.')
        m=mapper.parse(raw,velocity)
        return dict(kind='external',groups=[dict(**g,count=sum(z['group']==g['id'] for z in m['selected'])) for g in m['groups']])
    if action!='convert': raise ValueError('Acción desconocida')
    out=nki.parent/'out'
    if embedded:
        convert.convert(nki,out,sustain)
    else:
        if archive is None: raise ValueError('Adjunta el RAR de samples')
        m=mapper.parse(raw,velocity)
        if group not in range(len(m['groups'])): raise ValueError('Selecciona articulación')
        if m['groups'][group]['release_trigger'] or m['groups'][group]['reverse']: raise ValueError('Grupo release/reverse no compatible')
        samples=nki.parent/'samples'
        subprocess.run([sys.executable,*( ['--extract'] if getattr(sys,'frozen',False) else [str(ROOT/'motor/extract.py')] ),str(archive),str(samples)],check=True,timeout=180,capture_output=True)
        bridge.run(nki,samples,nki.parent/'decoded',group,velocity)
        smart.run(nki.parent/'decoded',out,count,policy='auto' if sustain else 'oneshot')
    h=next(out.glob('*.hdr')); d=h.with_suffix('.bin'); hb=bytearray(h.read_bytes()); hb[8:16]=re.sub('[^A-Z0-9]','',nki.stem.upper()).encode()[:8].ljust(8,b'\0'); db=d.read_bytes(); validate.validate(hb,db)
    return dict(name=hb[8:16].decode().strip('\0'),hdr=base64.b64encode(hb).decode(),bin=base64.b64encode(db).decode(),report=json.loads(next(out.glob('*.json')).read_text()),kind='embedded' if embedded else 'external')

def workbench(req):
    if not 1<=int(req.get('velocity',100))<=127 or not 1<=int(req.get('count',6))<=16: raise ValueError('Parámetros inválidos')
    name=Path(req['name']).name
    if not name.lower().endswith(('.nki','.sf2','.sfz','.dspreset','.dslibrary','.nkm','.nkb')): raise ValueError('Se requiere NKI, SF2, SFZ, DSPRESET o DSLIBRARY')
    if name.lower().endswith(('.nkm','.nkb')):
        f=multi.Multi(base64.b64decode(req['nki'],validate=True),int(req.get('velocity',100)))
        if req['action']=='inspect': return (dict(kind='multi',groups=f.groups(),warning='Selecciona programa y grupo; adjunta samples ZIP.'))
        if req['action']!='convert' or not req.get('archive'):raise ValueError('Se requiere ZIP de samples')
        n,h,d,r=f.convert(int(req['group']),base64.b64decode(req['archive'],validate=True),int(req.get('count',6)),bool(req.get('sustain',True))); return (dict(name=n,hdr=base64.b64encode(h).decode(),bin=base64.b64encode(d).decode(),report=r,kind='multi'))
    if name.lower().endswith(('.sfz','.dspreset','.dslibrary')):
        f=openformats.OpenInstrument(name,base64.b64decode(req['nki'],validate=True),base64.b64decode(req['archive'],validate=True) if req.get('archive') else None)
        if req['action']=='inspect': return (dict(kind='open',groups=f.groups()))
        if req['action']!='convert': raise ValueError('Acción desconocida')
        n,h,d,r=f.convert(int(req['group']),int(req.get('velocity',100)),int(req.get('count',6)),bool(req.get('sustain',True))); return (dict(name=n,hdr=base64.b64encode(h).decode(),bin=base64.b64encode(d).decode(),report=r,kind='open'))
    if name.lower().endswith('.sf2'):
        f=sf2.SF2(base64.b64decode(req['nki'],validate=True)); v=int(req.get('velocity',100)); k=int(req.get('count',6))
        if not 1<=v<=127 or not 1<=k<=16: raise ValueError('Parámetros inválidos')
        if req['action']=='inspect': return (dict(kind='sf2',groups=[dict(id=p['id'],name=f"{p['bank']}:{p['program']} {p['name']}",count=1) for p in f.presets()]))
        if req['action']!='convert': raise ValueError('Acción desconocida')
        n,h,d,r=f.convert(int(req['group']),v,k,bool(req.get('sustain',True))); return (dict(name=n,hdr=base64.b64encode(h).decode(),bin=base64.b64encode(d).decode(),report=r,kind='sf2'))
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/name;p.write_bytes(base64.b64decode(req['nki'],validate=True)); ar=None
        if req.get('archive'): ar=Path(tmp)/'samples.rar';ar.write_bytes(base64.b64decode(req['archive'],validate=True))
        result=process(p,req['action'],int(req.get('velocity',100)),req.get('group'),int(req.get('count',6)),bool(req.get('sustain',True)),ar)
    return (result)

class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*a,**kw): super().__init__(*a,directory=str(ROOT),**kw)
    def do_POST(self):
        try:
            if self.path not in ('/api/workbench','/api/bank','/api/autosampler','/api/vst3','/api/presets','/api/drum_pipeline','/api/universal_bank') or self.headers.get('X-C360')!='local' or self.headers.get('Origin') not in ('http://localhost:8765','http://127.0.0.1:8765'): raise ValueError('Solicitud no autorizada')
            n=int(self.headers['Content-Length']);
            if not 0<n<=200*1024*1024: raise ValueError('Tamaño máximo 200 MiB')
            req=json.loads(self.rfile.read(n))
            if self.path=='/api/universal_bank':
                from universal_bank import api
                self.reply(200,api(req));return
            if self.path=='/api/drum_pipeline':
                from drum_pipeline import api
                self.reply(200,api(req));return
            if self.path=='/api/presets':
                from preset_manager import api
                self.reply(200,api(req));return
            if self.path=='/api/vst3':
                from vstscan import scan
                from native_bridge import status, inspect, probe
                action=req.get('action')
                if action=='scan': result=scan()
                elif action=='status': result=status()
                elif action=='inspect': result=inspect(req.get('path'))
                elif action=="events":
                    from midi_events import preview
                    result=preview(req)
                elif action in ("plugin_parameters","save_plugin_state","plugin_window"):
                    from plugin_state import state
                    result=state(req)
                elif action=="render_plugin":
                    from render_audio import render_plugin
                    result=render_plugin(req)
                elif action=="render_reference":
                    from render_audio import render_reference
                    result=render_reference(req)
                elif action=="probe": result=probe(req.get("path"),req.get("cid"))
                else: raise ValueError('Acción desconocida')
                self.reply(200,result);return
            if self.path=='/api/autosampler':
                from gui_api import api
                self.reply(200,api(req));return
            if self.path=='/api/bank':
                self.reply(200,bank.run(req));return
            self.reply(200,workbench(req))
        except Exception as e: self.reply(400,{'error':str(e) or type(e).__name__})
    def reply(self,status,obj):
        b=json.dumps(obj).encode();self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Connection','close');self.close_connection=True;self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
if __name__=='__main__': ThreadingHTTPServer(('127.0.0.1',8765),Handler).serve_forever()
