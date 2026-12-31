"""Native Windows launcher test. Only copies .bat, with a dummy rover.py and NO platform tools."""
import os,sys,tempfile,shutil,subprocess
from pathlib import Path
if os.name!='nt' or not __debug__:raise SystemExit("Use native Windows Python 3.9+ without -O")
root=Path(sys.argv[1]).resolve()
system=Path(os.environ['SystemRoot'])/'System32'
cmd=system/'cmd.exe'
python=Path(sys.executable).resolve()
if python.name.lower()!='python.exe':raise SystemExit('Use python.exe')
with tempfile.TemporaryDirectory(prefix='RoverBAT-') as tmp:
    base=Path(tmp)
    stub=base/'WindowsApps'
    stub.mkdir()
    # Real system utility as a failing Python alias. It cannot run Python code.
    for alias in ('py.exe','python.exe','python3.exe'):
        shutil.copyfile(system/'where.exe',stub/alias)
    cases=[('direct',[python.parent]),('fallback',[stub,python.parent]),('missing',[stub])]
    # Optional path to a known working py.exe. Hide the first py, python and python3.
    if len(sys.argv)>2:
        py=Path(sys.argv[2]).absolute()
        assert py.is_file() and py.name.lower()=='py.exe'
        cases.append(('second-py',[stub,py.parent]))
    else:
        print('SKIP second-py: no known working py.exe path supplied')
    for folder in ['simple', '中文 空格 (R4) & 100% !']:
        d=base/folder
        d.mkdir()
        (d/'rover.py').write_text('from pathlib import Path\nimport sys\nwith Path(__file__).with_name("calls.txt").open("a") as f:\n    print(sys.argv[1],file=f)\nsys.exit(2)\n',encoding='ascii')
        for mode in ['check','diagnose','flash-clean','flash-all','verify-adb']:
            bat=mode+'.bat'
            shutil.copyfile(root/bat,d/bat)
            for case,dirs in cases:
                env=dict(os.environ,PATH=os.pathsep.join(str(x) for x in [*dirs,system]),ERRORLEVEL='73')
                result=subprocess.run([str(cmd),'/d','/v:on','/c',bat],cwd=d,env=env,
                    input=b'\r\n',stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=20)
                log=d/'calls.txt'
                if case=='missing':
                    assert result.returncode==1 and not log.exists(),(folder,mode,case,result.stdout)
                else:
                    assert result.returncode==2 and log.read_text().splitlines()==[mode],(folder,mode,case,result.stdout)
                    log.unlink()
                print('PASS',folder,mode,case)
