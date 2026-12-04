import io,json,zipfile,unittest,threading,urllib.request,subprocess,sys
from pathlib import Path
import server
ROOT=Path(__file__).resolve().parent
class Merge(unittest.TestCase):
 def test_routes(self):
  with server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler) as http:
   t=threading.Thread(target=http.serve_forever,daemon=True);t.start()
   try:
    for path in ('index.html','drum_web/index.html','drum_web/core.mjs','drum_web/worker.mjs','drum_web/portable.mjs','drum_web/sw.js','drum_web/manifest.webmanifest','drum_web/icon192.png','drum_web/icon512.png','vst3.html','autosampler.html','editor.html'):
     with urllib.request.urlopen(f'http://127.0.0.1:{http.server_port}/{path}',timeout=3) as r: self.assertEqual(r.status,200);self.assertTrue(r.read())
   finally:http.shutdown();t.join()
 def test_namespace(self):
  import portable
  self.assertEqual(Path(portable.__file__).resolve(),ROOT/'portable.py')
  subprocess.run([sys.executable,'-c','import portable,sampleio; from pathlib import Path; assert Path(portable.__file__).parent==Path.cwd(); assert Path(sampleio.__file__).parent==Path.cwd()'],cwd=ROOT/'drum_desktop/I97d1',check=True)
 def test_packaging(self):
  spec=(ROOT/'c360.spec').read_text();self.assertIn("'drum_web'",spec);self.assertIn('worker.mjs',spec)
if __name__=='__main__':unittest.main()
