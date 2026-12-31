"""Independent offline checks against a cleanly extracted R4. No subprocesses or devices."""
import sys,runpy,struct,re,io,os
from pathlib import Path,PureWindowsPath
from unittest.mock import patch
if not __debug__:raise RuntimeError("enable assertions")
def audit(event,args):
    if event.startswith(('subprocess.','socket.','os.system','os.exec')): raise AssertionError(event)
sys.addaudithook(audit)
root=Path(sys.argv[1]).resolve()
r=runpy.run_path(str(root/'rover.py'))
def check(p,kb,ok,sep,mutate=lambda x:x):
    lines=[]
    n=len(kb)
    for i,k in enumerate(kb,1):
        lines += [f"Sending sparse '{p}' {i}/{n} ({k} KB) OKAY [ 0.1s]",f"Writing '{p}' OKAY"]
    lines+=["Finished. Total time: 0.100s"]
    try:r['receipt'](sep.join(mutate(lines)),'flash',p,(root/'images'/(p+'.img')).stat().st_size)
    except r['Stop']:assert not ok,(p,kb[:3])
    else:assert ok,(p,kb[:3])
    global runs
    runs+=1
runs=0
for p in ('system','vendor','dsp'):
    file=root/'images'/(p+'.img')
    with file.open('rb') as f:
        f.seek(28); floor=0
        while header:=f.read(12):
            typ,_,blocks,n=struct.unpack('<HHII',header)
            if typ==0xcac1:floor+=n-12
            else:assert typ==0xcac2
            f.seek(n-12,1)
        assert floor==r['MIN_RAW'][p] and floor%1024==0
    for sep in ('\n','\r\n'):
        for count in (1,3,6,24,65):
            q,rem=divmod(floor//4096,count)
            a=[4*(q+1)]*rem+[4*q]*(count-rem)
            k=max(a)
            for i in range(count):
                broken=a[:];broken[i]-=4
                check(p,broken,False,sep)
            if count>1:
                # Same aggregate byte count, yet a block is split across two receipts.
                broken=a[:];broken[0]-=2;broken[-1]+=2
                check(p,broken,False,sep)
            check(p,[v+1 for v in a],True,sep)
            check(p,a,True,sep)
            check(p,[0]*count,False,sep)
            check(p,[1]*count,False,sep)
            check(p,[k+100]*count,False,sep)
            check(p,[floor//1024//count-1]*count,False,sep)
            check(p,a,False,sep,lambda rows:rows[:-1])
            check(p,a,False,sep,lambda rows:rows[1:])
            check(p,a,False,sep,lambda rows:rows+['USB read error'])
            check(p,a,False,sep,lambda rows:rows[:1]+["Writing 'boot' OKAY"]+rows[2:])
            if count>1:
                check(p,[0,2*k]+a[2:],False,sep)
                check(p,a,False,sep,lambda rows:rows[2:4]+rows[:2]+rows[4:])
                check(p,a,False,sep,lambda rows:rows[:2]*2+rows[4:])
                check(p,a,False,sep,lambda rows:rows[:2]+rows[4:])
        check(p,[floor//1024],True,sep)
        check(p,[floor//1024-1],False,sep)
        check(p,[(file.stat().st_size+1023)//1024],True,sep)
check('system',[520000]*3,False,'\n')
check('system',[520655]*3,False,'\n')
for n,chunk in [(7,240000),(24,65532)]:
    correct=[chunk]*(n-1)+[1561964-chunk*(n-1)]
    check('system',correct,True,'\n')
    for diff in (4,8,20,24):
        check('system',correct[:-1]+[correct[-1]-diff],False,'\n')
    if n==24:check('system',correct[:-1]+[correct[-1]+16],False,'\n')
check('system',[65082]*23+[1561964-65082*23],False,'\n')
check('vendor',[65532]*5+[30972],False,'\n')
check('vendor',[65532]*5+[30976],True,'\n')
print('PASS sparse receipt tests',runs)
runs=0
for sep in ('\n','\r\n'):
    field='battery-soc-ok:'
    fail="getvar:battery-soc-ok FAILED (remote: 'unknown variable')"
    tail='fastboot: error: Command failed'
    samples=[(0,field+' yes','ok'),(0,field+' TRUE','ok'),(0,'(bootloader) '+field+' 1','ok'),
        (0,field,'empty'),(1,fail,'unsupported'),(1,fail+sep+tail,'unsupported'),(0,fail,'unsupported')]
    for rc,value,result in samples:
        for end in ('',sep+'Finished. Total time: 0.02s'):
            assert r['power_reply'](rc,value+end)==result
            runs+=1
        for error in ['USB read failure','error: disconnected','x'*1200,field+' no',fail,'FAILED',field+' yes']:
            for text in (value+sep+error,error+sep+value):
                try:r['power_reply'](rc,text)
                except r['Stop']:runs+=1
                else:raise AssertionError(text)
    for rc in (0,1,2):
        for invalid in ('','Finished.',field+' no',field+' 0',field+' false',field+' unknown','unknown variable',tail):
            try:r['power_reply'](rc,invalid)
            except r['Stop']:runs+=1
            else:raise AssertionError(invalid)
print('PASS battery cases',runs)
runs=0
probe="Fetching super (offset=0, size=100000)             FAILED (fetch:super:0x00000000:0x00100000 request failed: remote: 'unknown command')"
detail="Failed to fetch first 1048576 bytes of super partition"
for nl in ('\r\n','\n'):
    for prefix in ([probe,detail],[probe],[detail],[probe,detail]*2,[probe,detail+'!'],
                   [probe.replace('100000)','200000)'),detail],
                   [probe.replace('0x00100000','0x00100001'),detail]):
        check('system',[1561965],prefix==[probe,detail],nl,lambda body:prefix+body)
    for reason in ('timeout','USB read failure','USB write failure','device disconnected','unknown command',
                   "remote: 'unknown command' USB error","remote: 'unknown command; timeout'","remote: 'denied'"):
        bad=probe.replace("remote: 'unknown command'",reason)
        check('system',[1561965],False,nl,lambda body:[bad,detail]+body)
print('PASS super cases',runs)
runs=0
keys={'product':'rover','unlocked':'yes','version-bootloader':'rover-06.02.06.04.08'}
keys.update({'partition-size:'+name:hex(512*n) for name,n in r['SECTORS'].items()})
for key,value in keys.items():
    for nl in ('\r\n','\n'):
        row=key+': '+value
        timer='Finished. Total time: 0.022s'
        for text in (row,'(bootloader) '+row+nl+timer,row+nl+timer):
            assert r['variable_reply'](key,text)==value
            runs+=1
        for err in (row,'USB read failure','USB write failure','warning: disconnected','timeout',
                    'error: data','device disconnected','failed','(bootloader) no','X'*700,'Finished. bad'):
            for text in (err+nl+row,row+nl+err,row+nl+timer+nl+err,row+' '+err):
                try:r['variable_reply'](key,text)
                except r['Stop']:runs+=1
                else:raise AssertionError(text)
print('PASS query cases',runs)
opts=r['process_options']
with patch.dict(opts.__globals__,Path=PureWindowsPath):
    for folder in [r'C:\Rover',r'C:\用户\中文 空格 (01) ! & 100%',r'D:\私有\123']:
        for part in ('system','vendor','recovery','userdata','cache'):
            cmd=['fastboot.exe','-s','SIM','flash',part,folder+'\\'+part+'.img']
            flags=opts(cmd,True,True)
            assert cmd[-1]==part+'.img' and flags==dict(cwd=folder,creationflags=0x08000200)
        for exe,extra in [('mke2fs.exe',['16384']),('make_f2fs.exe',[])]:
            cmd=[exe,folder+'\\cache.img']+extra
            assert opts(cmd,False,True)==dict(cwd=folder) and cmd[1]=='cache.img'
for mode in ('flash-clean','flash-all','diagnose','verify-adb','check'):
    b=(root/(mode+'.bat')).read_bytes()
    assert b.isascii() and b.endswith(b'\r\n') and not re.search(rb'(?<!\r)\n|\r(?!\n)',b)
    s=b.decode()
    assert 'DisableDelayedExpansion' in s and 'set "ENTRY=%~dp0rover.py"' in s
    assert s.count(' -I -B "%ENTRY%" ')==1 and (' -I -B "%ENTRY%" '+mode+'\r\nset "RC=%errorlevel%"\r\ngoto finish') in s
    assert 'call "%ENTRY%"' not in s and 'sys.version_info>=(3,9)' in s
    assert s.count('call :probe')==6 and 'windowsapps' not in s.lower()
    assert 'sys.exit(73 if ' in s and 'if errorlevel 73 if not errorlevel 74 goto execute' in s
    assert s.count('if "%errorlevel%"=="73" goto execute')==4
    scan=s.split(':scan\r\n',1)[1].split('goto missing',1)[0]
    assert scan.count('if errorlevel 73 if not errorlevel 74 goto execute')==2
    assert scan.index('set "OPT=-3"')<scan.index('where.exe $PATH:py.exe')<scan.index('call :probe')<scan.index('set "OPT="')<scan.index('where.exe $PATH:python.exe $PATH:python3.exe')
print('PASS Windows argv/cwd/flags model and BAT structure')
from types import SimpleNamespace as ns
class Fake(io.StringIO):
    def isatty(self):return True
    def fileno(self):return 0
events=[]
def flush(h):
    events.append(h)
    return len(events)==1
def dll(*a,**k):return ns(FlushConsoleInputBuffer=flush)
with patch.dict(sys.modules,msvcrt=ns(get_osfhandle=lambda fd:876543)),patch('ctypes.WinDLL',dll,create=True),patch.object(sys,'stdin',Fake()),patch.dict(r['clear_input'].__globals__,os=ns(name="nt")):
    r['clear_input']()
    try:r['clear_input']()
    except r['Stop']:pass
    else:raise AssertionError('Windows ignored failing FlushConsoleInputBuffer')
    assert events==[876543,876543]
for name in ('stdin','stdout'):
    with patch.object(sys,name,io.StringIO()):
        try:r['confirm']('ERASE ROVER')
        except r['Stop']:pass
        else:raise AssertionError(name)
print('PASS modelled Windows flush success/failure and redirected I/O rejection')
