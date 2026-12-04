import unittest, threading, urllib.request, subprocess, sys, re
from pathlib import Path
from html.parser import HTMLParser
import server
ROOT=Path(__file__).resolve().parent
PAGES=['index.html','editor.html','autosampler.html','vst3.html','presets.html','drum_web/index.html','universal.html']
class Parser(HTMLParser):
 def __init__(self):super().__init__();self.ids=[];self.links=[];self.current=[]
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if 'id' in a:self.ids.append(a['id'])
  if tag=='a' and 'href' in a:self.links.append(a['href'])
  if a.get('aria-current')=='page':self.current.append(a['href'])
class GUI(unittest.TestCase):
 def test_navigation(self):
  for page in PAGES:
   p=ROOT/page; parser=Parser();parser.feed(p.read_text());self.assertEqual(len(parser.current),1);self.assertEqual(len(parser.ids),len(set(parser.ids)))
   for target in PAGES:self.assertIn(('../' if '/' in page else '')+target,parser.links)
   for target in parser.links:
    if target.startswith(('http:', 'https:', '#')):continue
    file,_,anchor=target.partition('#');dest=p.parent/file;self.assertTrue(dest.is_file(),target)
    if anchor:self.assertIn('id="'+anchor+'"',dest.read_text())
 def test_http(self):
  with server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler) as h:
   t=threading.Thread(target=h.serve_forever,daemon=True);t.start()
   try:
    for path in PAGES+['studio.css','drum_web/studio.css','drum_web/sw.js']:
     with urllib.request.urlopen(f'http://127.0.0.1:{h.server_port}/{path}',timeout=3) as r:self.assertEqual(r.status,200);self.assertTrue(r.read())
   finally:h.shutdown();t.join()
 def test_assets(self):
  self.assertEqual((ROOT/'studio.css').read_bytes(),(ROOT/'drum_web/studio.css').read_bytes());self.assertIn("'./studio.css'",(ROOT/'drum_web/sw.js').read_text());self.assertIn("'.css'",(ROOT/'c360.spec').read_text())
if __name__=='__main__':unittest.main()
