"""Run release checks; real fixtures are optional and never bundled."""
import argparse, os, subprocess, sys, tempfile, time, urllib.request, zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--fixtures',type=Path);p.add_argument('--sdk',type=Path);a=p.parse_args()
 with tempfile.TemporaryDirectory() as t:
  env=os.environ.copy();env['C360_LIBRARY']=str(Path(t)/'library.db');env['C360_SESSIONS']=str(Path(t)/'sessions');env['C360_PRESETS']=str(Path(t)/'presets.db');env['C360_UNIVERSAL_DB']=str(Path(t)/'universal.db')
  def run(*cmd):
   print('RUN',*cmd,flush=True);subprocess.run(cmd,cwd=ROOT,env=env,check=True)
  if a.fixtures:
   f=a.fixtures.resolve();env['C360_TEST_FIXTURES']=str(f)
   with zipfile.ZipFile(f/'ConvertWithMoss-main.zip') as z:
    n=next(n for n in z.namelist() if n.endswith('/Kontakt680Template.nkm'));target=Path(t)/'fixture.nkm';target.write_bytes(z.read(n));env['C360_NKM_FIXTURE']=str(target)
  run('cmake','-S','native','-B','native/build','-DC360_VST3_SDK='+str(a.sdk.resolve() if a.sdk else ''))
  run('cmake','--build','native/build','--config','Release');run('ctest','--test-dir','native/build','-C','Release','--output-on-failure')
  run(sys.executable,'-m','unittest','discover','-v')
  for f in sorted(ROOT.glob('*.mjs')):run('node','--check',f.name)
  for f in ('test.mjs','test_batch.mjs','test_editor.mjs','test_polish.mjs','test_device_transfer.mjs'):run('node',f)
  for f in ('test.mjs','test_full.mjs','test_hardening.mjs','test_performance.mjs'):
   subprocess.run(['node',f],cwd=ROOT/'drum_web',env=env,check=True)
  if a.fixtures:
   run(sys.executable,'test_workbench.py',env['C360_TEST_FIXTURES'])
   # Refuse to use an already running server or its library.
   import socket
   with socket.socket() as s:
    if s.connect_ex(('127.0.0.1',8765))==0:raise RuntimeError('Port 8765 already occupied')
   server=subprocess.Popen([sys.executable,'server.py'],cwd=ROOT,env=env)
   try:
    for _ in range(100):
     if server.poll() is not None:raise RuntimeError('Server exited')
     try:
      with urllib.request.urlopen('http://127.0.0.1:8765/',timeout=1):break
     except OSError:time.sleep(.1)
    else:raise RuntimeError('Server did not start')
    run('node','test_real_batch.mjs')
   finally:server.terminate();server.wait(timeout=10)
  else:print('SKIP real NKI/NCW and HTTP batch: supply --fixtures')
  print('PASS requested regression checks; real VST3 processing not validated')
if __name__=='__main__':main()
