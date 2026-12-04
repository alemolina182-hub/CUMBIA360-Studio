from pathlib import Path
import re
from studio_version import VERSION, STAGE
ROOT=Path(__file__).resolve().parent
PAGES=[*ROOT.glob('*.html'),ROOT/'drum_web/index.html']
def sync():
 for p in PAGES:
  s=p.read_text(encoding='utf-8');s=re.sub(r'(<small>STUDIO · )[^<]+',lambda m:m[1]+VERSION,s);s=re.sub(r'(<h1>CUMBIA 360 STUDIO <small>)[^<]+',lambda m:m[1]+VERSION+' · '+STAGE,s);p.write_text(s,encoding='utf-8')
if __name__=='__main__':sync()
