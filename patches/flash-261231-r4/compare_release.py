"""Use the two deliverable ZIPs only, validate and unpack to a fresh test dir."""
from pathlib import Path
import hashlib,struct,zipfile,sys,ast,os
if not __debug__:raise SystemExit('Do not use -O')
old,new,target=map(Path,sys.argv[1:4])
def digest(f):
    h=hashlib.sha256()
    with f.open('rb') as stream:
        for x in iter(lambda:stream.read(1<<20),b''):h.update(x)
    return h.hexdigest()
def raw(path):
    with path.open('rb') as f:
        head=struct.unpack('<IHHHHIIII',f.read(28))
        assert head[:6]==(0xed26ff3a,1,0,28,12,4096)
        h=hashlib.sha256();count=0
        for _ in range(head[7]):
            kind,res,span,size=struct.unpack('<HHII',f.read(12))
            assert not res and span>0 and kind in (0xcac1,0xcac2)
            left=span*4096
            assert size==(left+12 if kind==0xcac1 else 16)
            word=f.read(4) if kind==0xcac2 else None
            while left:
                length=min(1<<20,left)
                data=word*(length//4) if word is not None else f.read(length)
                assert len(data)==length
                h.update(data);left-=length
            count+=span
        assert not f.read(1) and count==head[6]
        return count*4096,h.hexdigest()
assert digest(old)=='a66950fd3e0892f066fbe623794b9f8b50c2beb0ba1bbe7965fdc9ff74ae9346'
assert digest(new)+'  '+new.name==new.with_suffix('.zip.sha256').read_text().strip()
target.mkdir()
with zipfile.ZipFile(old) as a,zipfile.ZipFile(new) as b:
    assert sorted(a.namelist())==sorted(b.namelist()) and len(set(b.namelist()))==len(b.namelist())==33
    imgs=[n for n in a.namelist() if n.endswith('.img')]
    assert len(imgs)==20
    def constants(z):
        return {l.targets[0].id:ast.literal_eval(l.value) for l in ast.parse(z.read('rover.py')).body
                if isinstance(l,ast.Assign) and getattr(l.targets[0],'id','') in ('IMAGES','STOCK')}
    manifest=constants(b)
    assert constants(a)==manifest
    for name in b.namelist():
        assert not name.startswith(('/','__MACOSX')) and not any(c.startswith('.') for c in name.split('/'))
        if name.endswith('.sh'):assert (b.getinfo(name).external_attr>>16)&0o111
        p=target/name
        p.parent.mkdir(exist_ok=True)
        with b.open(name) as src,p.open('xb') as copy,a.open(name) as prev:
            for x in iter(lambda:src.read(1<<20),b''):
                if name in imgs or name=='更新内容.txt':assert x==prev.read(len(x)),name
                copy.write(x)
            if name in imgs or name=='更新内容.txt':assert not prev.read(1)
        if name in imgs:
            d=digest(p)
            assert d==(manifest['STOCK'] if name.startswith('rescue/') else manifest['IMAGES'][p.stem][2])
            print('MATCH',name,p.stat().st_size,d,flush=True)
        elif name.endswith('.sh'):p.chmod(0o755)
system=raw(target/'images/system.img')
vendor=raw(target/'images/vendor.img')
vb=target/'images/vbmeta.img'
assert system==(1610612736,'c213611863e2820adb5d4c2200c0bb0f4aa7b5396165fdc6e9b8d3185f9f34ea')
assert vendor==(536870912,'fc319d7910d3f28ac5d77c7493e0fbea94a6f943d627f6597b25e0d62e1ffe00')
assert digest(target/'images/recovery.img')=='bf4c24c211c1d6a6a64b51a8cefa9bf83c92c0817691002fdf3124b8f3f00301'
for undo in (False,True):
    f=Path('OTA试验/发布/1.13')/('Rover-1.13'+('-undo' if undo else '')+'.zip')
    with zipfile.ZipFile(f) as z:t=z.read('rover/patch.bin')
    magic,flags,blocks,count,frozen,src,dst,stable,length=struct.unpack_from('<8s4I32s32s32sQ',t)
    assert magic==b'ROVEROT1' and blocks*4096==system[0] and (src if undo else dst).hex()==system[1]
    fixed={}
    for i in range(frozen):
        p,sz,d=struct.unpack_from('<16sQ32s',t,128+56*i)
        fixed[p.rstrip(b'\0').decode()]=(sz,d.hex())
    assert fixed=={'vendor':vendor,'vbmeta':(vb.stat().st_size,digest(vb))}
    print('PASS',f.name,'system/vendor/vbmeta baseline')
print('PASS 20 unchanged images. RAW/FILL only.',system,vendor)
