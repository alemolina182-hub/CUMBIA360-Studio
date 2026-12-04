import tempfile,wave,math,struct
from pathlib import Path
from c360_import import build,prepare
with tempfile.TemporaryDirectory() as d:
    paths=[]
    for rate in (22050,44100,48000,96000):
        for ch in (1,2):
            p=Path(d)/f'{rate}_{ch}.wav'; paths.append(p)
            with wave.open(str(p),'wb') as w:
                w.setparams((ch,2,rate,0,'NONE','')); w.writeframes(b''.join(struct.pack('<h',int(12000*math.sin(2*math.pi*440*i/rate)))*ch for i in range(rate//10)))
            pcm,r=prepare(p); assert abs(len(pcm)-2205)<=1
            print('PASS',p.name,len(pcm))
    h,b,r=build('TEST',paths,True,True); assert h[6]==8
    for i in range(8): assert struct.unpack_from('<h',h,32+28*i+20)[0]==(36+i)*16
    print('PASS bank order, CRC, trim/normalize',len(b))
    for ps in ([],paths*3):
        try: build('TEST',ps)
        except ValueError: print('PASS invalid zone count')
        else: raise AssertionError
    p=Path(d)/'bad.wav'; p.write_bytes(b'bad')
    try: prepare(p)
    except ValueError: print('PASS invalid WAV')
    else: raise AssertionError
