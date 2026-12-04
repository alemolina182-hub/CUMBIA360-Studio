import numpy as np, tempfile, wave
from pathlib import Path
import hq, sampleio as s
from c360_import import build
for rate in (44100,48000,96000):
    t=np.arange(rate)/rate
    low=hq.resample(np.sin(2*np.pi*1000*t),rate)[200:-200]
    high=hq.resample(np.sin(2*np.pi*15000*t),rate)[200:-200]
    db=20*np.log10(np.sqrt(np.mean(high**2))/np.sqrt(np.mean(low**2)))
    assert db < -65 and abs(np.sqrt(np.mean(low**2))-.7071)<.002
    print('PASS alias rejection',rate,round(db,2),'dB')
x=[10000]*1000+[0]*5000
assert len(hq.optimize([x],1000)[0])==1441
assert hq.optimize([x],4000)==[x]
try: hq.optimize([[10000]*3000],1000)
except ValueError: print('PASS reject audible overflow')
else: raise AssertionError
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'test.wav'; hq.preview(p,[int(10000*np.sin(i*.1)) for i in range(2205)])
    h,b,r=build('TEST',[p],preview_dir=Path(d)/'preview'); assert len(b)==1103
    with wave.open(str(Path(d)/'preview/01_adpcm.wav')) as w: assert w.getnframes()==2205
    print('PASS bank and both preview WAVs')
print('PASS quiet tail optimization and no unnecessary trimming')
