"""Repackage a pinned, local V113 ZIP. Never modify or rebuild partition images."""
import hashlib,shutil,sys,zipfile,stat,ast
from limits import minimum
from pathlib import Path
here=Path(__file__).resolve().parent
old=here.parents[1]/'output/Rover-261231V113-R3/Rover_11_RMRL.240228.002_Mod-261231V113_fastboot-R3.zip'
pin='a66950fd3e0892f066fbe623794b9f8b50c2beb0ba1bbe7965fdc9ff74ae9346'
name=old.stem.removesuffix('-R3')+'-R4.zip'
modes=('check','diagnose','flash-clean','flash-all','verify-adb')
def sha(f):
    h=hashlib.sha256()
    with f.open('rb') as s:
        for b in iter(lambda:s.read(1<<20),b''):h.update(b)
    return h.hexdigest()
def require(ok):
    if not ok:raise ValueError('Release integrity check failed')
def startup(d):
    for m in modes:
        note={'flash-clean':'echo WARNING - ERASES ALL DATA. Matching build 374 required.',
              'flash-all':'echo DANGER - EXPERIMENTAL BOOT CHAIN FLASH. CAN PERMANENTLY BRICK THE WATCH.'}.get(m,'')
        text=(here/'launcher.bat.in').read_text().replace('@CAUTION@',note).replace('@MODE@',m)
        (d/(m+'.bat')).write_bytes(text.replace('\n','\r\n').encode('ascii'))
        f=d/(m+'.sh')
        f.write_text('#!/bin/sh\nset -eu\ncd "$(dirname "$0")"\n'+('echo "' + note[5:] + '"\n' if note else '')+
                     'exec python3 -I -B ./rover.py '+m+'\n')
        f.chmod(0o755)
    (d/'rover.py').write_bytes((here/'rover.py').read_bytes())
    (d/'README.txt').write_bytes((here/'README.txt').read_text().replace('\n','\r\n').encode('utf-8-sig'))
def stage(d):
    require(sha(old)==pin)
    d.mkdir()
    with zipfile.ZipFile(old) as z:
        paths=[n for n in z.namelist() if n.endswith('.img') or n=='更新内容.txt']
        require(len(paths)==21)
        z.extractall(d,members=paths)
    pinned=next(ast.literal_eval(x.value) for x in ast.parse((here/"rover.py").read_bytes()).body
                if isinstance(x,ast.Assign) and getattr(x.targets[0],"id",None)=="MIN_RAW")
    require(pinned=={i.stem:minimum(i) for i in (d/"images").glob("*.img")})
    startup(d)
def pack(d,target):
    with zipfile.ZipFile(old) as z: names=sorted(z.namelist())
    require(len(names)==33)
    for f in ['rover.py']:
        require((d/f).read_bytes()==(here/f).read_bytes())
    with zipfile.ZipFile(target/name,'x') as z:
        for n in names:
            f=d/n
            require(f.is_file() and not f.is_symlink())
            zi=zipfile.ZipInfo(n,(2026,12,31,12,0,0))
            zi.create_system=3
            zi.external_attr=(stat.S_IFREG|(0o755 if n.endswith('.sh') else 0o644))<<16
            zi.compress_type=zipfile.ZIP_DEFLATED
            zi._compresslevel=1
            zi.file_size=f.stat().st_size
            with f.open('rb') as s,z.open(zi,'w') as o:shutil.copyfileobj(s,o,1<<20)
    h=sha(target/name)
    with (target/(name+'.sha256')).open('x') as f:f.write(h+'  '+name+'\n')
    print(name,h)
if __name__=='__main__':
    if sys.argv[1]=='stage':stage(Path(sys.argv[2]))
    elif sys.argv[1]=='pack':pack(Path(sys.argv[2]),Path(sys.argv[3]))
    else:raise SystemExit('stage <new-dir> | pack <stage> <output-dir>')
