"""macOS SDK fastboot formatting check. Explicit IPv4 loopback emulator only. No USB discovery."""
import socket,struct,sys,threading,subprocess,runpy
from pathlib import Path
root=Path(sys.argv[1]).resolve()
fb=Path.home()/'Library/Android/sdk/platform-tools/fastboot'
engine=runpy.run_path(str(root/'rover.py'))
# Account for every block the SDK actually sent, including gaps between re-sparsed pieces.
import hashlib,re,os,tempfile
limit=int(sys.argv[2]) if len(sys.argv)>2 else 64
assert limit in (32,64,128,256)
expected={'system':'c213611863e2820adb5d4c2200c0bb0f4aa7b5396165fdc6e9b8d3185f9f34ea',
          'vendor':'fc319d7910d3f28ac5d77c7493e0fbea94a6f943d627f6597b25e0d62e1ffe00'}
state={p:[hashlib.sha256(),0] for p in expected}
def record(p,b):
    if p not in expected:return
    m,_,_,hs,cs,bs,count,n,_=struct.unpack_from('<I4H4I',b)
    assert (m,hs,cs,bs)==(0xed26ff3a,28,12,4096)
    pos=0;off=hs
    for i in range(n):
        kind,_,span,sz=struct.unpack_from('<2H2I',b,off)
        chunk=memoryview(b)[off+12:off+sz]
        if kind in (0xcac1,0xcac2):
            assert state[p][1]==pos
            if kind==0xcac1:
                assert len(chunk)==span*bs
                state[p][0].update(chunk)
            else:
                assert len(chunk)==4
                for j in range(0,span,256):
                    state[p][0].update(bytes(chunk)*(min(span-j,256)*1024))
            state[p][1]+=span
        else:
            assert kind==0xcac3 and not len(chunk)
        pos+=span;off+=sz
    assert pos==count and off==len(b)

def read(c,n):
    b=bytearray()
    while len(b)<n:
        chunk=c.recv(min(1<<20,n-len(b)))
        if not chunk:raise EOFError
        b+=chunk
    return bytes(b)
def serve(s):
    while True:
        c,addr=s.accept()
        with c:
            try:
                assert addr[0]=='127.0.0.1'
                read(c,4);c.sendall(b'FB01')
                def tx(b):c.sendall(struct.pack('>Q',len(b))+b)
                def frame():return read(c,struct.unpack('>Q',read(c,8))[0])
                while True:
                    a=frame().decode()
                    if a.startswith('getvar:'):
                        key=a[7:]
                        val={'max-download-size':hex(limit<<20),'product':'rover',
                             'unlocked':'yes','battery-soc-ok':'yes','version-bootloader':engine['BOOT']}.get(key,'')
                        if key.startswith('partition-size:'):val=hex(512*engine['SECTORS'].get(key.split(':')[1],0))
                        tx(b'OKAY'+val.encode())
                    elif a.startswith('download:'):
                        size=int(a[9:],16)
                        tx(b'DATA%08x'%size)
                        content=bytearray()
                        while size>0:
                            piece=frame();content.extend(piece);size-=len(piece)
                        assert size==0
                        tx(b'OKAY')
                    elif a.startswith(('flash:','erase:')):
                        if a.startswith('flash:'):record(a[6:],content)
                        tx(b'OKAY')
                    else:tx(b'FAILunknown command')
            except (EOFError,ConnectionError):pass
if not __debug__:raise SystemExit('assertions required')
s=socket.socket()
s.bind(('127.0.0.1',0))
s.listen()
threading.Thread(target=serve,args=(s,),daemon=True).start()
port=s.getsockname()[1]
failed=[]
control=['product','unlocked','version-bootloader','battery-soc-ok']+['partition-size:'+k for k in engine['SECTORS']]
for key in control:
    result=subprocess.run([str(fb),'-s','tcp:127.0.0.1:'+str(port),'getvar',key],stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=8,check=True)
    text=result.stdout.decode()
    if key=='battery-soc-ok':
        assert engine['power_reply'](0,text)=='ok',text
    else:
        value=engine['variable_reply'](key,text)
        if key.startswith('partition-size:'):
            assert int(value,0)==engine['SECTORS'][key.split(':')[1]]*512
        else:
            assert value==dict(product='rover',unlocked='yes',**{'version-bootloader':engine['BOOT']})[key]
print('PASS local SDK getvar',len(control),flush=True)
# Exercise both erasure and transfer of actual host-generated empty filesystems.
work=tempfile.TemporaryDirectory(prefix="本机模拟 分区 ")
empty=Path(work.name)
for name,fs in [('userdata','f2fs'),('cache','ext4')]:
    size=engine['SECTORS'][name]//8*4096
    image=empty/(name+'.img')
    command=([fb.parent/'make_f2fs','-S',str(size),'-g','android',image] if fs=='f2fs' else
        [fb.parent/'mke2fs','-t','ext4','-b','4096','-E','android_sparse','-O','uninit_bg',image,str(size//4096)])
    subprocess.run(command,check=True,env=dict(os.environ,MKE2FS_CONFIG=str(fb.parent/'mke2fs.conf')),capture_output=True)
    engine['validate_fs'](image,size,fs)
for op,part in [('flash',k) for k in engine['FULL']]+[(act,n) for n in ('userdata','cache') for act in ('erase','flash')]:
    f=root/'images'/(part+'.img')
    if part in ('userdata','cache'):f=empty/(part+'.img')
    args=[str(fb),'-s','tcp:127.0.0.1:'+str(port),op,part]+([str(f)] if op=='flash' else [])
    p=subprocess.run(args,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=45)
    text=p.stdout.decode(errors='replace')
    try:
        assert p.returncode==0
        engine['receipt'](text,op,part,f.stat().st_size if op=='flash' else None)
        if 'Sending sparse' in text:
            amounts=[int(x) for x in re.findall(r"\((\d+) KB\)",text)]
            print('SIZES KiB',part,len(amounts),sum(amounts),'file',f.stat().st_size//1024,flush=True)
        if part in expected:
            value,num=state[part]
            print('received',part,num,value.hexdigest(),flush=True)
            assert num*4096==engine['SECTORS'][part]*512 and value.hexdigest()==expected[part]
        print('PASS',op,part,text.count('Sending sparse'),flush=True)
    except Exception:
        failed.append(part)
        print('REJECT',part,repr(text[:440]),repr(text[-105:]),flush=True)
work.cleanup()
assert not failed,failed
