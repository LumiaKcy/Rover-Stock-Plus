"""Read R3 and R4 directly. Identical synthetic transcripts, forbidden process and network access."""
import hashlib,sys,zipfile,struct,types
from pathlib import Path
from unittest.mock import patch
def guard(e,a):
    if e.startswith(('subprocess.', 'os.system','os.exec','os.posix_spawn','socket.')):raise RuntimeError(e)
if not __debug__:raise SystemExit('Assertions required')
sys.addaudithook(guard)
old,new=map(Path,sys.argv[1:3])
def load(path):
    m=types.ModuleType("offline")
    m.__file__=str(path/'rover.py')
    with zipfile.ZipFile(path) as z:
        exec(compile(z.read('rover.py'),m.__file__,'exec'),m.__dict__)
    return m
r3,r4=load(old),load(new)
with zipfile.ZipFile(new) as z:
    blocks={}
    for p in ('system','vendor','dsp'):
        with z.open('images/'+p+'.img') as stream:
            head=stream.read(28)
            assert int.from_bytes(head[12:16],'little')==4096
            n=0
            while chunk:=stream.read(12):
                kind,res,span,size=struct.unpack('<HHII',chunk)
                if kind==0xcac1:n+=span
                else:assert kind==0xcac2
                left=size-12
                while left:
                    piece=stream.read(min(left,1<<20))
                    assert piece
                    left-=len(piece)
            blocks[p]=n
            assert n*4096==r4.MIN_RAW[p]
print('Sparse RAW blocks',blocks,flush=True)
def accepts(mod,func):
    try:func(mod)
    except mod.Stop:return False
    return True
def compare(name,func,before=True,after=False):
    results=tuple(accepts(m,func) for m in (r3,r4))
    assert results==(before,after),(name,results)
    print('PASS',name,'R3',results[0],'R4',results[1])
def receipt(p,amounts,lead=''):
    pairs=[f"Sending sparse '{p}' {i}/{len(amounts)} ({k} KB) OKAY\nWriting '{p}' OKAY\n" for i,k in enumerate(amounts,1)]
    return lambda m:m.receipt(lead+''.join(pairs)+'Finished. Total time: 0.02s','flash',p)
for p,n,limit in [('system',24,65532),('system',7,240000),('vendor',6,65532)]:
    size=blocks[p]*4
    v=[limit]*(n-1)+[size-(n-1)*limit]
    compare(f'{p}/{n}/control',receipt(p,v),True,True)
    for lost in ([4,20] if n==24 else [4]):
        shortened=v[:-1]+[v[-1]-lost]
        assert sum((k*1024+1023-40)//4096 for k in shortened)<blocks[p]
        compare(f'{p}/{n}/minus{lost}KiB',receipt(p,shortened))
    compare(f'{p}/{n}/same-total',receipt(p,[v[0]+2,v[1]-2]+v[2:]))
for reason in ["remote: 'unknown command'",'USB read failure','timeout','device disconnected']:
    prefix=f"Fetching super (offset=0, size=100000) FAILED (fetch:super:0x00000000:0x00100000 request failed: {reason})\nFailed to fetch first 1048576 bytes of super partition\n"
    compare('super '+reason,receipt('system',[1561965],prefix),True,reason.startswith('remote:'))
for key,value in [('product','rover'),('unlocked','yes'),('version-bootloader',r4.BOOT),('partition-size:system','1610612736')]:
    def test(m):
        with patch.object(m,'bound',return_value=f'{key}: {value}\r\nUSB read failure'):
            m.getvar(None,key)
    compare('mixed '+key,test)
def drift(m):
    error="getvar:battery-soc-ok FAILED (remote: 'unknown variable')"
    m.need(m.power_reply(1,error)==m.power_reply(0,'battery-soc-ok:'),'different battery statuses')
compare('unsupported-to-empty',drift)
