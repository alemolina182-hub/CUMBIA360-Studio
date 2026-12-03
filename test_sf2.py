import struct as st, numpy as np
from server import sf2
P=st.pack
def chunk(t,b):return t+P('<I',len(b))+b+b'\0'*(len(b)%2)
def L(t,*c):return chunk(b'LIST',t+b''.join(c))
x=(np.sin(np.arange(10000)*2*np.pi*440/22050)*12000).astype('<i2')
ph=P('<20sHHHIII',b'Test',0,0,0,0,0,0)+P('<20sHHHIII',b'EOP',0,0,1,0,0,0)
ins=P('<20sH',b'Tone',0)+P('<20sH',b'EOI',2)
sh=P('<20sIIIIIBbHH',b'A',0,10000,1000,9000,22050,69,0,0,1)+P('<20sIIIIIBbHH',b'EOS',0,0,0,0,0,0,0,0,0)
pd=L(b'pdta',chunk(b'phdr',ph),chunk(b'pbag',P('<4H',0,0,1,0)),chunk(b'pgen',P('<4H',41,0,0,0)),chunk(b'inst',ins),chunk(b'ibag',P('<6H',0,0,2,0,4,0)),chunk(b'igen',P('<10H',44,127<<8|80,54,3,58,69,53,0,0,0)),chunk(b'shdr',sh))
b=chunk(b'RIFF',b'sfbk'+L(b'sdta',chunk(b'smpl',x.tobytes()))+pd);f=sf2.SF2(b);assert len(f.presets())==1;assert not f.zones(0,50);assert len(f.zones(0,100))==1
n,h,d,r=f.convert(0,100,6,True);assert r['zones'][0]['loop']=='original';assert h[59]==2;assert len(d)==5000
print('PASS: synthetic SF2 preset, global velocity, PCM, loop, CRC, ADPCM')
