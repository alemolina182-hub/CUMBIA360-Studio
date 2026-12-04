import unittest
from pathlib import Path
from studio_version import VERSION,STAGE
from sync_version import PAGES
class RC(unittest.TestCase):
 def test_version(self):
  for p in PAGES:
   if 'studio-brand' in p.read_text(encoding='utf8'): self.assertIn('STUDIO · '+VERSION,p.read_text(encoding='utf8'))
  self.assertIn(VERSION+' · '+STAGE,Path('index.html').read_text())
 def test_packaging(self):
  s=Path('c360.spec').read_text();compile(s,'c360.spec','exec')
  for x in ("collect_all('numpy')","collect_all('scipy')","numpy._core._exceptions","np_bins+sp_bins"):self.assertIn(x,s)
  self.assertIn('BUILD_DEPENDENCIES.txt',Path('.github/workflows/windows.yml').read_text())
