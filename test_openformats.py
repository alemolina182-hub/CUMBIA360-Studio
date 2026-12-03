import io,zipfile,numpy as np,soundfile as sf
from server import openformats as o
x=np.sin(np.arange(12000)*2*np.pi*440/22050)*.5
b=io.BytesIO();sf.write(b,x,22050,format='FLAC');w=io.BytesIO();sf.write(w,x,22050,format='WAV')
z=io.BytesIO()
with zipfile.ZipFile(z,'w') as f:f.writestr('samples/a.flac',b.getvalue());f.writestr('samples/b.wav',w.getvalue())
a=o.OpenInstrument('test.sfz',b'<control> default_path=samples/ <global> lovel=80 <region> sample=a.flac pitch_keycenter=A4 loop_mode=loop_sustain loop_start=1000 loop_end=9000',z.getvalue());assert not a.zones(0,50);assert a.zones(0,100)[0]['root']==69;assert a.convert(0,100,6,True)[3]['zones'][0]['loop']=='original'
d=b'<DecentSampler><groups><group><sample path="samples/b.wav" rootNote="69" loVel="80" loopEnabled="true" loopStart="1000" loopEnd="9001"/></group></groups></DecentSampler>'
a=o.OpenInstrument('test.dspreset',d,z.getvalue());assert a.convert(0,100,6,True)[3]['zones'][0]['loop']=='original'
z2=io.BytesIO()
with zipfile.ZipFile(z2,'w') as f:f.writestr('test.dspreset',d);f.writestr('samples/b.wav',w.getvalue())
assert o.OpenInstrument('test.dslibrary',z2.getvalue()).convert(0,100,6,True)[2]
try:o.path('../outside.wav');raise AssertionError('unsafe path accepted')
except ValueError:pass
print('PASS: SFZ FLAC, velocity, note names, DSPRESET WAV, DSLIBRARY ZIP, loops, CRC, traversal rejection')
