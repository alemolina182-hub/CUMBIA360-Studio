import tempfile, wave, struct, zlib
from pathlib import Path
import numpy as np
import hq
from bank_editor import Bank
with tempfile.TemporaryDirectory() as d:
 p=Path(d); a=p/'a.wav'; b=p/'b.wav'; hq.preview(a,[12000]*2205); hq.preview(b,[-8000]*1103)
 k=Bank('TEST'); k.add(a); k.add(b); assert k.waveform(0,20)==[(12000,12000)]*20; print('PASS real waveform')
 z=k.zones[0]; z.start=100; z.end=1100; z.fade_in_ms=5; z.fade_out_ms=5; z.gain_db=6
 x,c=k.render(0); assert len(x)==1000 and x[0]==x[-1]==0 and max(x)>23000 and c==0; print('PASS markers gain fades')
 z.gain_db=24; assert k.render(0)[1]>0; z.gain_db=6; print('PASS clipping detection')
 assert k.budget()['used']==1052; k.move(0,1); assert k.zones[1].path==str(a); print('PASS budget and reorder')
 k.save(p/'project.json'); j=Bank.load(p/'project.json'); assert j.zones==k.zones; print('PASS project roundtrip')
 for compressed in (False,True):
  j.preview(1,p/'preview.wav',compressed)
  with wave.open(str(p/'preview.wav')) as w: assert w.getnframes()==1000 and w.getframerate()==22050
 print('PASS PCM and ADPCM previews')
 r=j.export(p/'bank'); h=(p/'bank.hdr').read_bytes(); data=(p/'bank.bin').read_bytes(); assert len(h)==480 and len(data)==1052 and struct.unpack_from('<I',h,20)[0]==zlib.crc32(data); print('PASS bank export CRC')
 j.zones[0].end=999999
 try: j.render(0)
 except ValueError: print('PASS invalid marker rejection')
 else: raise AssertionError
 j=Bank(); [j.add(a) for _ in range(16)]
 try: j.add(a)
 except ValueError: print('PASS zone limit')
 else: raise AssertionError
