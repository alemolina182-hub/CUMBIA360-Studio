import struct,zlib,sys
from pathlib import Path
if __package__:
    from . import sampleio as s
else:
    import sampleio as s

def require(ok):
    if not ok: raise ValueError("Instrumento C360 inválido")

def validate(h,d):
    magic,v,n,_,name,size,crc=struct.unpack_from('<IHBB8sII',h);require(len(h)==480 and magic==0x504D5346 and v==1 and 1<=n<=16 and size==len(d)<=81408 and crc==zlib.crc32(d))
    off0=0; high=-1
    for i in range(n):
        off,frames,ls,le,rate,root,pred,idx,lo,hi,mode=struct.unpack_from('<5I2h4B',h,32+28*i)
        require(off==off0 and 0<=ls<=le<frames and idx<=88 and 0<rate<=4<<16 and lo==high+1 and lo<=hi and mode in (0,1,2))
        off0+= (frames+1)//2;high=hi; require(off0<=size)
        p=j=0
        for t in range(frames):
            if t==ls and mode: require((p,j)==(pred,idx))
            c=(d[off+t//2]>>(4*(t%2)))&15;step=s.IMA_STEP[j];delta=(step>>3)+sum((step>>shift) for bit,shift in [(4,0),(2,1),(1,2)] if c&bit);p=max(-32768,min(32767,p+(-delta if c&8 else delta)));j=max(0,min(88,j+s.IMA_IDX[c&7]))
    require(off0==size and high==127)
if __name__=='__main__':
    for p in map(Path,sys.argv[1:]): validate(p.read_bytes(),p.with_suffix('.bin').read_bytes());print(p.name,'PASS')
