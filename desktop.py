"""Desktop entry point, also supports isolated archive extraction in frozen builds."""
import sys, threading, webbrowser, os
from pathlib import Path
from studio_version import VERSION

def self_test():
    import json, urllib.request
    from server import Handler, ThreadingHTTPServer, ROOT
    from native_bridge import status
    import numpy, scipy, soundfile, sounddevice, mido, rtmidi, tkinter
    if status()['mode']!='SDK': raise AssertionError('SDK engine unavailable')
    from packaging_assets import REQUIRED
    for name in REQUIRED:
        if not (ROOT/name).is_file(): raise RuntimeError('Missing resource: '+name)
    with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server:
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            for page in ('index.html','editor.html','universal.html','vst3.html','presets.html','autosampler.html','drum_web/index.html','device_transfer.mjs','drum_web/worker.mjs'):
                with urllib.request.urlopen(f'http://127.0.0.1:{server.server_port}/{page}',timeout=5) as r:
                    if r.status!=200 or not r.read(): raise RuntimeError('Invalid resource: '+page)
        finally: server.shutdown();thread.join()
    print(json.dumps({'status':'PASS','sdk':'SDK','ui':'HTTP','dependencies':'imported'}))

def main():
    if sys.argv[1:]==['--self-test']:
        self_test();return
    if len(sys.argv)==4 and sys.argv[1]=='--extract':
        import runpy
        sys.argv=sys.argv[1:]
        runpy.run_path(str(Path(__file__).resolve().parent/'motor/extract.py'),run_name='__main__')
        return
    from server import Handler, ThreadingHTTPServer
    import tkinter as tk
    from tkinter import messagebox
    root=tk.Tk(); root.title('CUMBIA 360 Studio '+VERSION); root.geometry('420x220')
    try: server=ThreadingHTTPServer(('127.0.0.1',8765),Handler)
    except OSError as e:
        messagebox.showerror('CUMBIA 360 Studio',f'No se pudo iniciar: {e}'); root.destroy(); return
    thread=threading.Thread(target=server.serve_forever,daemon=True); thread.start()
    url='http://127.0.0.1:8765/'
    tk.Label(root,text='CUMBIA 360 STUDIO',font=('Segoe UI',20,'bold')).pack(pady=20)
    tk.Button(root,text='Abrir Studio',command=lambda:webbrowser.open(url)).pack(pady=5)
    tk.Label(root,text='Mantén esta ventana abierta mientras utilizas Studio.').pack(pady=10)
    def close():
        server.shutdown(); server.server_close(); root.destroy()
    root.protocol('WM_DELETE_WINDOW',close)
    root.after(100,lambda:webbrowser.open(url)); root.mainloop()
if __name__=='__main__': main()
