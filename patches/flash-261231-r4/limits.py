"""Generate raw payload lower bounds for the pinned release images. No signing or device access."""
import struct,sys
from pathlib import Path
def count(f,size):
    total=0
    while size:
        b=f.read(min(size,4096))
        if not b:raise ValueError('truncated')
        if len(b)<4 or b!=(b[:4]*1024)[:len(b)]:total+=len(b)
        size-=len(b)
    return total
def minimum(path):
    with path.open('rb') as f:
        if f.read(4)!=b'\x3a\xff\x26\xed':
            f.seek(0)
            return count(f,path.stat().st_size)
        f.seek(0)
        head=struct.unpack('<I4H4I',f.read(28))
        assert head[1:6]==(1,0,28,12,4096)
        required=0
        for _ in range(head[7]):
            kind,_,n,size=struct.unpack('<2H2I',f.read(12))
            if kind==0xcac1:
                assert size==12+n*4096
                required+=n*4096  # re-splitting an existing sparse container preserves RAW
                f.seek(n*4096,1)
            else:
                assert kind in (0xcac2,0xcac3,0xcac4)
                f.seek(size-12,1)
        assert not f.read()
        return required
if __name__=='__main__':
    print({p.stem:minimum(p) for p in sorted((Path(sys.argv[1])/'images').glob('*.img'))})
