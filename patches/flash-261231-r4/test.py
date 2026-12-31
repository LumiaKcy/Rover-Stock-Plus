"""仅 macOS 本地。假设备工具独占 PATH。Android 格式化器仅处理本机临时文件。"""
import os,sys,re,select,time,signal,pty,tempfile,shutil,subprocess,runpy,concurrent.futures
from pathlib import Path
root=Path(sys.argv[1]).resolve()
sdk=Path.home()/'Library/Android/sdk/platform-tools'
assert not (root/'platform-tools').exists()
for name in ('adb','fastboot'):assert not (root/name).exists()
assert __debug__
fake=r'''#!/bin/sh
set -eu
echo "$*" >> "$TMPDIR/trace"
case "$*" in
 --version) echo "fastboot version 37.0.3-mock"; exit 0;;
 version) echo "Android Debug Bridge version 1.0.41"; exit 0;;
 devices)
 if [ "$(basename "$0")" = adb ]; then echo "List of devices attached"; echo "SIM12345678 device"; exit 0; fi
 if [ "$CASE" = listMixed ];then echo "USB read failure" >&2; fi
 n=$(grep -c '^devices$' "$TMPDIR/trace")
 if [ "$CASE" = multi ]; then echo "SIM98765432 fastboot"; fi
 if [ "$CASE" = lost ] && [ "$n" -gt 3 ]; then exit 0; fi
 if [ "$CASE" = swap ] && [ "$n" -gt 1 ]; then echo "SIM98765432 fastboot"; else echo "SIM12345678 fastboot"; fi
 exit 0;;
 "-d get-serialno") echo SIM12345678; exit 0;;
esac
[ "$1" = -s ] && [ "$2" = SIM12345678 ] || exit 1
shift 2
case "$1" in
getvar)
 case "$2" in
 battery-soc-ok) v=yes
 case "$CASE" in
 drift|reverseDrift)
  n=$(grep -c '^devices$' "$TMPDIR/trace")
  if { [ "$n" = 1 ] && [ "$CASE" = drift ]; } || { [ "$n" != 1 ] && [ "$CASE" = reverseDrift ]; }; then
   echo "getvar:battery-soc-ok FAILED (remote: 'unknown variable')" >&2;exit 1
  fi
  v="";;
 low)v=no;; unavailable)v="";; battfail)exit 1;; blank)exit 0;;
 unsupported|mixed|mixed_rc0)
 echo "getvar:battery-soc-ok FAILED (remote: 'GetVar Variable Not found')" >&2
 if [ "$CASE" != unsupported ];then echo 'error: USB read failure' >&2;fi
 if [ "$CASE" = mixed_rc0 ];then exit 0;fi
 echo 'fastboot: error: Command failed' >&2;exit 1;;
 yeserror) echo 'USB error' >&2;;
 powerchange)if [ "$(grep -c '^devices$' "$TMPDIR/trace")" -gt 1 ]; then v=""; fi;;
 esac;;
 product) v=rover; if [ "$CASE" = wrong ]; then v=other; fi;;
 unlocked) v=yes; if [ "$CASE" = locked ]; then v=no; fi;;
 version-bootloader) v=rover-06.02.06.04.08
 case "$CASE" in cn*)v=rover-03.02.35.03.16;; boot)v=rover-99;;esac;;
 SIZE_CASES
 *) exit 7;;
 esac
 if [ "$CASE" = second ] && [ "$2" = partition-size:recovery ] && [ "$(grep -c '^devices$' "$TMPDIR/trace")" -gt 1 ]; then v=1; fi
 if [ "$CASE" = size ] && [ "$2" = partition-size:recovery ]; then v=33554431; fi
 if [ "$CASE" = badboot ] && [ "$2" = partition-size:boot ]; then v=100; fi
 if [ "$CASE" = baddtbo ] && [ "$2" = partition-size:dtbo ]; then v=100; fi
 if [ "$CASE" = data ] && [ "$2" = partition-size:userdata ]; then v=123; fi
 case "$CASE-$2" in
 productUSB-product|sizeUSB-partition-size:system|unlockUSB-unlocked|versionUSB-version-bootloader)
 echo "USB read failure";;
 dupProduct-product)echo "$2: $v";;
 secondUSB-partition-size:system)if [ "$(grep -c '^devices$' "$TMPDIR/trace")" -gt 1 ];then echo "USB read failure" >&2;fi;;
 esac
 echo "$2: $v" >&2
 echo "Finished. Total time: 0.12s" >&2;;
flash|erase)
 if [ "$1" = flash ]; then [ -f "$3" ] || exit 1; verb=Writing; else verb=Erasing; fi
 if [ "$1" = flash ]; then
    cause="remote: 'unknown command'"
    case "$CASE" in
     probeUSB)cause='USB read failure';;probeTimeout)cause='timeout';;probeLost)cause='device disconnected';;
    esac
    echo "Fetching super (offset=0, size=100000)             FAILED (fetch:super:0x00000000:0x00100000 request failed: $cause)"
    echo "Failed to fetch first 1048576 bytes of super partition"
 fi
 case "$CASE-$2" in
 signal-system|cnSignal-sbl1)
 echo active > "$TMPDIR/active"
 /bin/sleep 0.8
 echo done > "$TMPDIR/done";;
 esac
 if [ "$CASE" = fail ] && [ "$2" = vendor ]; then echo 'FAILED SIM12345678'; exit 1; fi
 if [ "$CASE" = silent ] && [ "$2" = recovery ]; then echo 'FAILED (write error)'; fi
 case "$CASE-$2" in
    vendorShort-vendor|missing4-system|missing20-system|allShort-system|equalTotal-system|sdk24-system|sdk7-system)
      count=24;most=65532;last=$((1561964-23*most))
      case "$CASE" in
        vendorShort)count=6;last=30972;;
        missing4)last=$((last-4));;
        missing20|allShort)last=$((last-20));;
        equalTotal)most=65082;last=$((1561964-23*most));;
        sdk7)count=7;most=240000;last=$((1561964-6*most));;
      esac
      i=1
      while [ "$i" -le "$count" ];do
        if [ "$i" = "$count" ];then most=$last;fi
        echo "Sending sparse '$2' $i/$count ($most KB) OKAY"
        echo "Writing '$2' OKAY";i=$((i+1))
      done
      echo "Finished. Total time: 0.01s";exit 0;;
 esac
 if [ "$1" = flash ] && [ "$2" = system ]; then
    nk=520656
    case "$CASE" in
    tiny) echo "Sending sparse 'system' 1/1 (1 KB) OKAY"; echo "Writing 'system' OKAY"; echo 'Finished. Total time: 0.01s';exit 0;;
    zeros)nk=0;; shortsize)nk=520000;; oversized)nk=999999;;esac
    for i in 1 2 3; do
      if [ "$CASE" = trunc ] && [ "$i" = 2 ]; then break; fi
      if [ "$i" = 3 ] && [ "$nk" = 520656 ]; then nk=520652; fi
      echo "Sending sparse 'system' $i/3 ($nk KB) OKAY [ 0.1s]"
      if [ "$CASE" = timeout ] && [ "$i" = 2 ]; then echo "Writing 'system' timed out"; break; fi
      echo "Writing 'system' OKAY [ 0.001s]"
    done
    echo "Finished. Total time: 0.01s"; exit 0
 fi
 if [ "$1" = flash ]; then
    bytes=$(wc -c < "$3")
    echo "Sending '$2' ($((bytes/1024)) KB) OKAY [ 0.002s]"
 fi
 if [ "$CASE" = mismatch ]; then echo "Writing 'boot' OKAY"; else echo "$verb '$2'     OKAY [ 0.01s]"; fi
 echo 'Finished. Total time: 0.01s';;
reboot)echo OKAY;;
get-state)echo device;;
get-serialno)echo SIM12345678;;
shell)
 shift
 case "$*" in
 "getprop ro.product.device") echo rover;;
 "getprop ro.build.fingerprint"|"getprop ro.vendor.build.fingerprint")echo 'Mobvoi/rover/rover:11/RMRL.240228.002/374:user/release-keys';;
 "getprop ro.build.display.id")echo RMRL.240228.002-Mod-261231V113;;
 "getprop ro.build.id")echo RMRL.240228.002;;
 "getprop ro.lmk.thrashing_limit")echo 30;;
 "getprop ro.config.per_app_memcg")echo false;;
 "getprop persist.traced.enable")echo 0;;
 "getprop "*|"settings get "*|pidof*)echo 1;;
 "cat /system/etc/rover-release")echo id=1.13;;
 "cat /proc/meminfo")echo 'SwapTotal: 786428 kB';;
 "cat /proc/mounts")echo '/dev/a /data f2fs rw 0 0';echo '/dev/b /cache ext4 rw 0 0';;
 "cat /sys/block/zram0/comp_algorithm")echo '[lz4]';;
 "pm path "*)echo package:/system/app/file.apk;;
 "ls "*)echo "$2";;
 "dumpsys package local.rover.update")if [ "$CASE" = stale ];then echo versionCode=1130;else echo versionCode=1131;fi;;
 "dumpsys package local.rover.theme")echo versionCode=9;;
 "dumpsys package com.google.android.wearable.app")echo versionCode=790469999;;
 "cmd overlay list --user 0") for v in OVERLAY_NAMES; do echo "[x] $v"; done;;
 "cmd overlay dump "*)echo "mPackageName: local.rover.power_profile_overlay
mState: STATE_ENABLED
mIsEnabled: true
mBaseCodePath: /product/overlay/RoverPowerProfileOverlay.apk";;
 "cmd overlay lookup "*)echo "Found initial: local.rover.power_profile_overlay
res/xml/power_profile.xml";;
 *)exit 8;;
 esac;;
*) exit 9;;
esac
'''
r=runpy.run_path(str(root/'rover.py'))
sizes=dict(sbl1=1024,rpm=1024,tz=4096,devcfg=512,dsp=32768,modem=172032,cmnlib=2048,cmnlib64=2048,keymaster=2048,sec=32,btlver=2,aboot=2048,splash=22528,dtbo=16384,vbmeta=128,boot=65536,vendor=1048576,system=3145728,recovery=65536,cache=131072,userdata=9865031)
assert r['SECTORS']==sizes
fake=fake.replace('SIZE_CASES','\n'.join('partition-size:'+p+')v='+hex(n*512)+';;' for p,n in sizes.items())).replace('OVERLAY_NAMES',' '.join(r['OVERLAYS']))
clean='vbmeta vendor system recovery'.split()
full='sbl1 rpm tz devcfg dsp modem cmnlib cmnlib64 keymaster sec btlver aboot splash dtbo vbmeta boot vendor system recovery'.split()
def interact(target,mode,case,env,d):
    m,slave=pty.openpty()
    cmd=['/bin/sh',str(target/(mode+'.sh'))]
    p=subprocess.Popen(cmd,stdin=slave,stdout=slave,stderr=slave,env=env,start_new_session=True)
    os.close(slave)
    data=b'';codes=[];offset=0;sent=False
    if case=='preload':
        os.write(m,b'MATCH 374\nPOWER 70\nERASE ROVER\nREBOOT\n')
    start=time.monotonic()
    try:
        while time.monotonic()-start<55:
            if not sent and (d/'active').exists():
                assert os.getpgid(p.pid)==p.pid and p.pid!=os.getpgrp()
                for sig in ([signal.SIGINT,signal.SIGINT,signal.SIGTERM] if case=='signal' else [signal.SIGHUP]):
                    os.killpg(p.pid,sig);time.sleep(.04)
                sent=True
            if select.select([m],[],[],.035)[0]:
                try:raw=os.read(m,16384)
                except OSError:break
                if not raw:break
                data+=raw
                match=re.search(rb'Type \[([A-Z0-9 ]+) ([0-9]{6})\] without brackets, Enter alone cancels: ',data[offset:])
                if match:
                    offset+=match.end()
                    phrase,number=match.groups()
                    assert number not in codes
                    answer=phrase+b' '+number
                    if case in ('cancel','skiprisk','cnskip','preload'):answer=b'ERASE ALL ROVER'
                    if case=='nopower' and phrase==b'POWER 70':answer=b'ERASE ROVER'
                    if case=='reuse' and codes:answer=phrase+b' '+codes[0]
                    if case=='queued' and not codes:answer+=b'\nPOWER 70\nERASE ROVER\nREBOOT'
                    if case=='earlyboot' and phrase==b'ERASE ROVER':answer+=b'\nREBOOT'
                    if ((case=='earlyboot' and phrase==b'REBOOT') or (case=='queued' and codes) or case=='preload'):
                        time.sleep(.15)
                        assert p.poll() is None, 'consumed queued input'
                        answer=b''
                    codes.append(number)
                    os.write(m,answer+b'\n')
            elif p.poll() is not None:break
        p.wait(timeout=3)
    finally:
        os.close(m)
        if p.poll() is None:p.kill();p.wait()
    if case in ('signal','cnSignal'):assert sent and (d/'done').exists()
    if case=='preload':assert len(codes)==1
    if case=='earlyboot':assert len(codes)==4
    if case=='queued':assert len(codes)==2
    if case in ('clean','all','cnAll'):assert len(codes)==(5 if case=='cnAll' else 4)
    return p,data.decode(errors='replace')
def run(item):
    case,mode,expected=item
    with tempfile.TemporaryDirectory(prefix='模拟 表 ') as t:
        d=Path(t)
        for f in ('adb','fastboot'):
            (d/f).write_text(fake)
            (d/f).chmod(0o755)
        for f in ('make_f2fs','mke2fs','mke2fs.conf'):
            if case!='missing' or f!='make_f2fs':subprocess.run(['/bin/cp','-c',sdk/f,d/f],check=True)
        subprocess.run(["/bin/cp","-cR",sdk/"lib64",d/"lib64"],check=True)
        target=root
        if case=='corrupt':
            target=d/'bad'
            subprocess.run(['/bin/cp','-cR',root,target],check=True)
            with (target/'images/recovery.img').open('r+b') as f:f.write(b'BAD')
        env=dict(os.environ,PATH=t+':/usr/bin:/bin',TMPDIR=t,CASE=case)
        for f in ('adb','fastboot'):assert shutil.which(f,path=env['PATH'])==str(d/f)
        bat=(target/(mode+'.bat')).read_text()
        assert bat.count('"%ENTRY%" '+mode+'\n')==1
        assert 'DisableDelayedExpansion' in bat and 'set "OPT=-3"' in bat and 'set "ENTRY=%~dp0rover.py"' in bat
        p,out=interact(target,mode,case,env,d)
        log=''.join(x.read_text() for x in d.glob('Rover113-*.log'))
        trace=(d/'trace').read_text() if (d/'trace').exists() else ''
        assert p.returncode==expected,(case,out[-1400:])
        for fault,msg in {"boot":"Unsupported bootloader","cn":"Unsupported bootloader","swap":"Target changed",
                          "second":"Unexpected layout recovery","wrong":"Wrong product","locked":"Bootloader is locked",
                          "multi":"Expected exactly one","size":"Unexpected layout recovery","data":"Unexpected layout userdata",
                          "cancel":"Cancelled before partition writes"}.items():
            if case==fault:assert msg in out,(fault,out[-400:])
        assert log and 'SIM12345678' not in log+out and 'SIM98765432' not in log+out
        assert 'com.mobvoi.wear.sms.aw' not in trace
        ops=[' '.join(line.split()[2:4]) for line in trace.splitlines() if line.startswith('-s ') and line.split()[2] in ('flash','erase','reboot')]
        if mode=='diagnose' and expected==3:
            assert '至少 70%' in out and '[WARN]' in out
        if case in ('drift','reverseDrift'):assert 'Target changed' in out
        if case in ('missing4','missing20','allShort','equalTotal','vendorShort'):
            assert 'whole RAW blocks' in out and 'Do NOT reboot' in out
            seq=full if mode=='flash-all' else clean
            assert ops==['flash '+k for k in seq[:seq.index('vendor' if case=='vendorShort' else 'system')+1]]
        elif case.startswith('probe'):
            assert 'Do NOT reboot' in out and ops==['flash '+('sbl1' if mode=='flash-all' else 'vbmeta')]
        elif case in ('signal','cnSignal','tiny','zeros','shortsize','oversized'):
            assert 'Do NOT reboot' in out and ops==(['flash sbl1'] if case=='cnSignal' else ['flash vbmeta','flash vendor','flash system']),(case,out[-700:])
        elif case in ('fail','lost','silent','mismatch','trunc','timeout'):
            assert 'Do NOT reboot' in out and ops==['flash '+v for v in clean][:dict(fail=2,lost=1,silent=4,mismatch=1,trunc=3,timeout=3)[case]],(case,out)
        elif expected==0 and mode.startswith('flash-'):
            assert ops==['flash '+v for v in (clean if mode=='flash-clean' else full)]+['erase userdata','flash userdata','erase cache','flash cache']+([] if case=='earlyboot' else ['reboot'])
        else:assert not ops
        if case=='corrupt':assert 'Wrong size/hash' in out
        if case=='missing':assert 'Missing' in out
        if mode=='check':assert set(trace.splitlines())<=set(['version','--version'])
        if case=='stale':assert '1130' in out
        print('PASS',mode,case,expected,len(ops),flush=True)
def deny():
    g=r['allow'].__globals__
    fb=Path('/fake/fastboot');adb=Path('/fake/adb')
    g.update(SERIAL='SIM',TOOLS={'fastboot':fb,'adb':adb})
    n=0
    for mode in ('check','diagnose','verify-adb','flash-clean','flash-all','unknown'):
        g.update(MODE=mode,WRITING=True)
        for tool,commands in [(fb,['flashing unlock','oem unlock','flashing lock','erase system','erase persist','erase modem','-w','flash boot wrong.img','flash recovery stock.img','boot x','getvar all','reboot-bootloader','set_active a','flash:raw system x']), (adb,['shell rm -rf /','shell settings put global a 1','shell pm uninstall x','shell getprop foo','shell ls /data','shell cat /proc/meminfo ; reboot','reboot','push a b','sideload a','root'])]:
            for c in commands:
                g['NEXT']=tuple(c.split())
                assert not r['allow'](tool,['-s','SIM',*c.split()])
                n+=1
    print('PASS 白名单拒绝',n)
if __name__=='__main__':
    deny()
    cases=[('ok','check',0),('normal','diagnose',0),('verify','verify-adb',0),('stale','verify-adb',1),('clean','flash-clean',0),('all','flash-all',0),('cnAll','flash-all',0),('missing','check',1)]
    cases += [('skiprisk','flash-all',2),('cnskip','flash-all',2),('nopower','flash-clean',2),('unavailable','flash-clean',0)]
    cases += [(c,'flash-clean' ,2 if c=='cancel' else 1) for c in 'badboot baddtbo low battfail trunc timeout multi swap wrong locked boot cn size second data fail lost silent mismatch corrupt cancel'.split()]
    cases += [(c,'flash-clean',1) for c in 'tiny zeros shortsize oversized mixed mixed_rc0 blank yeserror powerchange signal'.split()]
    cases += [(c,'flash-clean',2) for c in ('preload','reuse','queued')]
    cases += [('earlyboot','flash-clean',0),('unsupported','flash-clean',0),('cnSignal','flash-all',1)]
    cases += [(v,'flash-clean',1) for v in 'drift reverseDrift listMixed productUSB sizeUSB unlockUSB versionUSB dupProduct secondUSB vendorShort missing4 missing20 equalTotal probeUSB probeLost'.split()]
    cases += [('probeTimeout','flash-all',1),('allShort','flash-all',1),('sdk24','flash-clean',0),('sdk7','flash-clean',0)]
    cases += [(v,'diagnose',3) for v in ('unavailable','unsupported')]
    if len(sys.argv)>2:
        cases=cases[:1] if sys.argv[2]=='check' else cases[int(sys.argv[2])::3]
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(run,cases))
