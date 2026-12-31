"""Rover 261231V113 / Flash R4 (based on RC3). Standard library only. Generated release constants below."""
import secrets
import signal
from contextlib import contextmanager
import hashlib
import os
from pathlib import Path
import re
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parent
DISPLAY = "RMRL.240228.002-Mod-261231V113"
IMAGES = {'aboot': (928492, 928492, 'e3a48049604bb759239b6277eb0c9f75e493400c9a75f818e9064dfdf9dd1b78'),
 'boot': (33554432, 33554432, '84cb7878f48a9867c6154e3107377b4d9098acb5a5680da4fef7b904bc80626b'),
 'btlver': (21, 21, '8a5b9034a806864cd870242e4313a0acdc3e21353d6ac3e3ffda4bad5025d835'),
 'cmnlib': (205672, 205672, 'a24759acb399f779ee90222bda79f82c8ed3774ede73e987031e2e5f771f2122'),
 'cmnlib64': (265016, 265016, 'bf1ae8d2e2365388ccaa5897b29a19b3e83a370b9fbb1ff2a1c3f7732e6208f9'),
 'devcfg': (38220, 38220, 'efc7307e27ae638f2912e6fdb493a9439463e82e6f72f866a33a46b027c49582'),
 'dsp': (6132160, 16777216, 'fa9dd26d23bc5bbf339b19b816558766f47d1a57c63dc682c5b1da79e4144d2d'),
 'dtbo': (8388608, 8388608, '000fd61659be742b0dd2295e45e60b37810b9df164d08f4473d875633daca70a'),
 'keymaster': (319728, 319728, 'd4197a17fcd9f485e14ebf6b85e3f3eba80ae7725f2b9d7d124324273d64e739'),
 'modem': (88080384, 88080384, 'b0ddce2333f5869fc83af25e4072e4dd14870f739b83ac88eac12c5ce489d897'),
 'recovery': (33554432, 33554432, 'bf4c24c211c1d6a6a64b51a8cefa9bf83c92c0817691002fdf3124b8f3f00301'),
 'rpm': (168824, 168824, 'a77f02f75f9e9f627788c49049d92639326ae60eaf0676cb2b7400b06a6ca91b'),
 'sbl1': (386520, 386520, '7e64c435da780f44830c8dab84d192892d9952c925fa550c3c0f7b3ef7de29cd'),
 'sec': (80, 80, 'ae2626dda2397756de650d9b56cac98d0346ceab2bd1c350dbbbba767b10a7ab'),
 'splash': (20261, 20261, 'd78dffd80bbf698cb3e7b9d422e97b284018fb0d8975d2aefddc7c0cd83cbe14'),
 'system': (1599452420, 1610612736, '6806c33ba30cecba7d00f16eefa4e64cf1520a3188e5d3b54784058f97e38ee7'),
 'tz': (1556352, 1556352, '34a2b14a5f7b0d253210d636c75822af288fe65bfcfe79867e150e4392ac49f2'),
 'vbmeta': (4096, 4096, '66539b9b9220ca2511af6fd75b50194c8e1305e7a79984d5a758176be4ea39bd'),
 'vendor': (367243840, 536870912, '8030af54aebbf3604eeb81b9b1d76dbdfe5d8bfc5697dfb7e93358c38a94490c')}
STOCK = "43ae5064b03a5355474438fd62bd5b23f551577ffdd461a534aea7077ca6cfd1"
FULL = "sbl1 rpm tz devcfg dsp modem cmnlib cmnlib64 keymaster sec btlver aboot splash dtbo vbmeta boot vendor system recovery".split()
CLEAN = ["vbmeta", "vendor", "system", "recovery"]
FP = "Mobvoi/rover/rover:11/RMRL.240228.002/374:user/release-keys"
BOOT = "rover-06.02.06.04.08"
CN_BOOT = "rover-03.02.35.03.16"
# Counts in 512-byte sectors from the reference Rover GPT.
SECTORS = dict(sbl1=1024, rpm=1024, tz=4096, devcfg=512, dsp=32768,
               modem=172032, cmnlib=2048, cmnlib64=2048, keymaster=2048,
               sec=32, btlver=2, aboot=2048, splash=22528, dtbo=16384,
               vbmeta=128, boot=65536, vendor=1048576, system=3145728,
               recovery=65536, cache=131072, userdata=9865031)
LOG = None
SERIAL = ""
LAST = ""
WRITING = False
WARNINGS = []
SUFFIX = ".exe" if os.name == "nt" else ""


class Stop(Exception):
    pass


class Cancel(Exception):
    pass


def need(ok, message):
    if not ok:
        raise Stop(message)


def say(msg, console=True):
    msg = str(msg)
    if SERIAL:
        msg = msg.replace(SERIAL, "<watch>")
    if LOG:
        LOG.write(time.strftime("%H:%M:%S ") + msg + "\n")
        LOG.flush()
    if console:
        print(msg, flush=True)


def warn(msg):
    WARNINGS.append(msg)
    say("[WARN] " + msg)


MODE = ""
NEXT = None
MK = None
TOOLS = {}

def allow(tool,args):
    """每次调用都检查工具路径、受限参数和当前阶段。"""
    name = tool.name.lower()
    a = tuple(map(str,args))
    if name in ("mke2fs"+SUFFIX,"make_f2fs"+SUFFIX):
        return MODE in ("check","flash-clean","flash-all") and (tool,a)==MK
    if name not in ("adb"+SUFFIX,"fastboot"+SUFFIX) or TOOLS.get(name)!=tool:
        return False
    if name=="adb"+SUFFIX:
        if a==("version",):return MODE in ("check","verify-adb")
        if MODE!="verify-adb":return False
        if a in (("devices",),("-d","get-serialno")):return True
        if not SERIAL or a[:2]!=("-s",SERIAL):return False
        if a[2:] in (("get-state",),("get-serialno",)):return True
        return a[2:3]==("shell",) and a[3:] in READ_ONLY
    if a==("--version",):return MODE in ("check","diagnose","flash-clean","flash-all")
    if MODE not in ("diagnose","flash-clean","flash-all"):return False
    if a==("devices",):return True
    if not SERIAL or a[:2]!=("-s",SERIAL):return False
    if len(a)==4 and a[2]=="getvar":
        return a[3] in ["product","unlocked","version-bootloader","battery-soc-ok"]+["partition-size:"+p for p in SECTORS]
    if MODE=="diagnose" or a[2:]!=NEXT:return False
    if a[2:]==("reboot",):return not WRITING and LAST=="flash cache"
    if not WRITING or len(a)<4:return False
    if a[3] in ("userdata","cache"):
        return a[3] in GENERATED and ((len(a)==4 and a[2]=="erase") or
              (len(a)==5 and a[2]=="flash" and a[4]==str(GENERATED[a[3]])))
    return (len(a)==5 and a[2]=="flash" and a[3] in (FULL if MODE=="flash-all" else CLEAN)
            and a[4]==str(ROOT/"images"/(a[3]+".img")))

# A write is a transaction. No caller may continue on an ambiguous receipt.
PENDING = None
GENERATED = {}
SPARSE = {"system","vendor","dsp","userdata","cache"}


def interrupted(signum, frame):
    global PENDING
    if PENDING is None:
        PENDING = signum
        try:
            os.write(2, b"\nStop requested. Wait for current command. Do NOT unplug or reboot.\n")
        except OSError:
            pass


@contextmanager
def protect_writes():
    # Register only after the last prompt. Do not raise inside communicate().
    saved={}
    try:
        for name in ("SIGINT","SIGBREAK","SIGHUP","SIGTERM"):
            sig=getattr(signal,name,None)
            if sig is not None:
                saved[sig]=signal.signal(sig,interrupted)
        yield
    finally:
        for sig,old in saved.items():
            signal.signal(sig,old)


def check_stop():
    need(PENDING is None,"Stop requested. No further commands will be sent.")


def process_options(cmd,writing,windows):
    opt={}
    if writing:
        if windows:
            # CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW, even on a Ctrl+Break console.
            opt["creationflags"]=0x00000200 | 0x08000000
        else:
            opt["start_new_session"]=True
    if windows:
        # Popen uses CreateProcessW. Native tools get ASCII basenames, including mkfs.
        exe=Path(cmd[0]).name.lower()
        if exe in ("make_f2fs.exe","mke2fs.exe"):
            index=-1 if exe=="make_f2fs.exe" else -2
        elif exe=="fastboot.exe" and cmd[3:4]==["flash"]:
            index=-1
        else:
            return opt
        path=Path(cmd[index])
        need(path.is_absolute() and path.name.isascii(),"Bad native file path")
        opt["cwd"]=str(path.parent)
        cmd[index]=path.name
    return opt


# Existing sparse images retain their RAW payload when split. For plain
# files the SDK may first convert uniform blocks into 4-byte FILL records.
# Derived by limits.py and tied to IMAGES.
MIN_RAW = {'aboot': 834284,
 'boot': 12804096,
 'btlver': 21,
 'cmnlib': 205672,
 'cmnlib64': 265016,
 'devcfg': 38220,
 'dsp': 6131712,
 'dtbo': 364544,
 'keymaster': 303344,
 'modem': 56242176,
 'recovery': 20672512,
 'rpm': 156536,
 'sbl1': 386520,
 'sec': 80,
 'splash': 16165,
 'system': 1599451136,
 'tz': 856064,
 'vbmeta': 4096,
 'vendor': 367243264}
TEMP_LIMITS = {}


def volume(part, amounts):
    # Count possible bytes, allowing a sub-KiB reporting error on EACH chunk.
    # Each sparse piece may contain a file header and leading/trailing skips.
    if part in IMAGES:
        mandatory,expanded=MIN_RAW[part],IMAGES[part][1]
        container=IMAGES[part][0] if part in SPARSE else None
    else:
        need(part in TEMP_LIMITS,"Missing generated image limits")
        mandatory,expanded,container=TEMP_LIMITS[part]
    pieces=len(amounts)
    blocks=(expanded+4095)//4096
    need(0<pieces<=blocks and all(k>0 for k in amounts),"Invalid sparse transfer size: "+part)
    reported=sum(amounts)*1024
    # A sparse piece has its own 28-byte header and at least one 12-byte
    # record. A RAW block must fit in ONE piece, even after KiB rounding.
    required_blocks=(mandatory+4095)//4096
    ceiling=blocks*(4096+16)+pieces*96
    if container is not None:
        need(mandatory%4096==0,"Invalid RAW block count")
        ceiling=min(ceiling,container+pieces*96)

    def plausible(round_up):
        capacity=metadata=0
        for k in amounts:
            # Use a consistent display rule for the entire invocation.
            low=k*1024-(1023 if round_up else 0)
            high=k*1024+(0 if round_up else 1023)
            whole=(high-40)//4096
            capacity+=whole
            metadata+=max(40,low-whole*4096)
        least=reported-(1023*pieces if round_up else 0)
        return (capacity>=required_blocks and least<=ceiling
                and 4096*required_blocks+metadata<=ceiling)

    need(required_blocks>0 and (plausible(False) or plausible(True)),
         f"Impossible sparse transfer for {part}: {sum(amounts)} KiB, "
         f"{pieces} pieces, need {required_blocks} whole RAW blocks")
    say(f"[OK] {part}: {pieces} sparse pieces, {sum(amounts)} KiB reported",False)


def receipt(text,op,part,length=None):
    """Accept only complete fastboot send/write pairs, or a single erase."""
    def ok(value):
        need(value,"Incomplete or unexpected fastboot receipt for "+op+" "+part+"; see log")
    lines=[s.strip() for s in text.splitlines() if s.strip()]
    # Only the single observed unsupported-command probe is benign.
    if lines and lines[0].startswith("Fetching super "):
        ok(op=="flash" and len(lines)>=2 and re.fullmatch(
            r"Fetching super \(offset=0, size=100000\)[ \t]+FAILED "
            r"\(fetch:super:0x00000000:0x00100000 request failed: remote: 'unknown command'\)",
            lines[0]) and lines[1]=="Failed to fetch first 1048576 bytes of super partition")
        del lines[:2]
    # On a small download buffer libsparse probes known raw images before
    # converting them. Never exempt this diagnostic on a real sparse file.
    if lines and lines[0]=="Invalid sparse file format at header magic":
        ok(op=="flash" and part in IMAGES and part not in SPARSE and
           len(lines)>1 and lines[1].startswith("Sending sparse '"))
        lines.pop(0)
    while lines and lines[0].startswith("Warning: skip copying "):
        p=re.escape(part)
        ok(op=="flash" and re.fullmatch(
            r"Warning: skip copying "+p+r" image avb footer (?:due to sparse (?:image|"+p+r" image)|"
            r"\("+p+r" partition size: \d+, "+p+r" image size: \d+\))\.?",lines[0]))
        lines.pop(0)
    ok(lines and re.fullmatch(r"Finished\.(?: Total time: \d+(?:\.\d+)?s)?",lines.pop(),re.I))
    # Old tools may split "... OKAY" across two lines.
    rows=[]
    for line in lines:
        if line.startswith("OKAY") and rows and rows[-1].endswith("..."):
            rows[-1]+=" "+line
        else:
            rows.append(line)
    tail=r"(?:\.\.\.)?\s+OKAY(?:\s*\[\s*\d+(?:\.\d+)?s\s*\])?"
    p=re.escape(part)
    if op=="erase":
        ok(len(rows)==1 and re.fullmatch(r"Erasing '"+p+"'"+tail,rows[0],re.I))
        return
    ok(op=="flash" and rows and len(rows)%2==0)
    amounts=[]
    pairs=len(rows)//2
    for i in range(pairs):
        label=str(i+1)+"/"+str(pairs)
        send,write=rows[i*2:i*2+2]
        simple=re.fullmatch(r"Sending '"+p+r"' \((\d+) KB\)"+tail,send,re.I)
        if simple:
            ok(pairs==1 and length is not None and
               int(simple[1]) in (length//1024,(length+1023)//1024))
        else:
            piece=re.fullmatch(r"Sending sparse '"+p+"' "+label+r" \(([0-9]{1,10}) KB\)"+tail,send,re.I)
            ok(piece and (part in SPARSE or part in IMAGES))
            amounts.append(int(piece[1]))
        ok(re.fullmatch(r"Writing '"+p+"'(?: "+label+r")?"+tail,write,re.I))


    if amounts:
        volume(part,amounts)


def run(tool, *args, timeout=30, env=None):
    need(allow(tool,args),"Command outside allowlist")
    cmd = [str(tool), *map(str, args)]
    say("> " + " ".join(cmd), False)
    writing = tool.name.lower()=="fastboot"+SUFFIX and cmd[3:4] in (["flash"],["erase"])
    length = Path(cmd[5]).stat().st_size if writing and cmd[3]=="flash" else None
    options = process_options(cmd,writing,os.name=="nt")
    if writing:
        need(timeout is None,"Write timeout forbidden")
    check_stop()
    try:
        proc = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT if writing else subprocess.PIPE,
                              timeout=timeout, env=env, **options)
    except subprocess.TimeoutExpired as e:
        say("timeout", False)
        raise Stop(tool.name + " timed out")
    out, err = [b.decode("utf-8", "replace").strip(" \r\n\t") for b in (proc.stdout, proc.stderr or b"")]
    both = (out + "\n" + err).strip(" \r\n\t")
    listing = args and args[0] == "devices"
    hide = listing or "get-serialno" in args or "dumpsys" in args
    say("exit={} {}".format(proc.returncode, "<hidden>" if hide else both), False)
    if (tool.name.lower()=="fastboot"+SUFFIX and len(args)==4 and
            args[2:]==("getvar","battery-soc-ok")):
        # Inspect the ENTIRE reply before generic truncation or error handling.
        return power_reply(proc.returncode,both)
    need(proc.returncode == 0, tool.name + " failed: " + ("hidden" if hide else both[-450:]))
    if tool.name.lower() == "fastboot" + SUFFIX:
        if listing:
            need(not err,"Unexpected fastboot devices diagnostic. Check USB and drivers.")
            return out
        if writing:
            receipt(both, args[2], args[3], length)
        else:
            need(not re.search(r"(?im)^\s*(?:FAILED\b|fastboot: error:|error:)",both),both[-450:])
        return both
    return out


def find_tool(name):
    file = name + SUFFIX
    # Do not search the caller's working directory implicitly on Windows.
    paths=[ROOT/"platform-tools"/file,ROOT/file]
    for directory in os.get_exec_path():
        if os.name=="nt":
            directory=directory.strip().strip('"')
        if Path(directory).is_absolute():
            paths.append(Path(directory)/file)
    for path in paths:
        if path and Path(path).is_file() and os.access(path, os.X_OK):
            tool = Path(path).resolve()
            need(tool.name.lower()==file, "Unexpected tool name")
            TOOLS[file]=tool
            banner=run(tool, "--version" if name=="fastboot" else "version")
            prefix="fastboot version " if name=="fastboot" else "Android Debug Bridge version "
            need(banner.startswith(prefix),"Unexpected version output for "+name)
            say(banner.splitlines()[0])
            return tool
    raise Stop("Missing " + file + ". Extract complete Android Platform Tools next to this script.")


def safe_path(path, directory=False):
    info = path.lstat()
    need(not (getattr(info, "st_file_attributes", 0) & 1024)
         and (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)),
         "Refusing link, reparse point or invalid file: " + str(path))
    return info


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as src:
        for block in iter(lambda: src.read(2**20), b""):
            h.update(block)
    return h.hexdigest()


def snapshot(path):
    info = safe_path(path)
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def images(parts):
    need(set(IMAGES) == set(FULL) == set(MIN_RAW), "Invalid or missing built-in release manifest")
    folder = ROOT / "images"
    safe_path(folder, True)
    files = {}
    for p in parts:
        path = folder / (p + ".img")
        size, expanded, sha = IMAGES[p]
        before = snapshot(path)
        need(before[2] == size and digest(path) == sha and snapshot(path) == before,
             "Wrong size/hash or file changed: " + path.name)
        need(0 < expanded <= SECTORS[p]*512, "Image exceeds GPT: " + p)
        files[p] = path, before
        say("[OK] SHA256 " + p)
    return files


def unchanged(entry):
    path, before = entry
    safe_path(path.parent, True)
    need(snapshot(path) == before, "Changed since preflight: " + str(path))


def validate_fs(path, size, fs):
    # Validate the Android sparse container, first superblock and block counts.
    length = safe_path(path).st_size
    with path.open("rb") as f:
        def read(n):
            b = f.read(n)
            need(len(b) == n, "Truncated " + fs)
            return b
        magic, major, _, hdr, ch, bs, blocks, chunks, _ = struct.unpack("<I4H4I", read(28))
        need((magic,major,hdr,ch,bs) == (0xed26ff3a,1,28,12,4096)
             and blocks*bs == size and 0 < chunks <= blocks+1, "Bad sparse header: " + fs)
        count = 0
        required = 0
        for i in range(chunks):
            kind, _, n, total = struct.unpack("<HHII", read(12))
            data = {0xcac1:n*bs, 0xcac2:4, 0xcac3:0, 0xcac4:4}.get(kind)
            need(data is not None and total == data+12 and f.tell()+data <= length
                 and (n == 0) == (kind == 0xcac4), "Bad sparse chunk: " + fs)
            if kind==0xcac1:
                required += data
            if i == 0:
                need(kind == 0xcac1 and n > 0, "Missing superblock: " + fs)
                sb = read(bs)[1024:]
                if fs == "f2fs":
                    valid = (sb[:4] == bytes.fromhex("1020f5f2") and
                             struct.unpack_from("<Q",sb,36)[0] == blocks)
                else:
                    valid = (sb[56:58] == bytes.fromhex("53ef") and
                             struct.unpack_from("<I",sb,4)[0] == blocks and
                             struct.unpack_from("<I",sb,24)[0] == 2)
                need(valid, "Bad filesystem superblock: " + fs)
                data -= bs
            f.seek(data, 1)
            count += n
        need(f.tell() == length and count == blocks, "Incomplete " + fs)
        TEMP_LIMITS[path.stem]=(required,size,length)


def prepare(fb, tmp, sizes):
    global MK
    if os.name=="nt":
        need(len(str(tmp))<=210 and not tmp.drive.startswith("\\\\"),"Use a short local Windows TEMP folder")
    need(shutil.disk_usage(tmp).free >= 256*1024**2, "Need 256 MiB free in temp directory")
    say("Temporary disk free: " + str(shutil.disk_usage(tmp).free) + " bytes",False)
    conf = fb.parent / "mke2fs.conf"
    need(conf.is_file(), "Missing mke2fs.conf in " + str(fb.parent))
    safe_path(conf)
    if os.name=="nt":
        shutil.copyfile(conf,tmp/"mke2fs.conf")
        conf=Path("mke2fs.conf")
    files = {}
    for part, fs, name in [("userdata","f2fs","make_f2fs"),("cache","ext4","mke2fs")]:
        tool = fb.parent / (name + SUFFIX)
        need(tool.is_file(), "Missing " + str(tool))
        path = tmp / (part + ".img")
        size = sizes[part] // 4096 * 4096
        say("Building temporary " + fs + " image on PC")
        safe_path(tool)
        params = (("-S",size,"-g","android",path) if fs=="f2fs" else
                  ("-t","ext4","-b","4096","-E","android_sparse","-O","uninit_bg",path,size//4096))
        MK = (tool,tuple(map(str,params)))
        try:
            run(tool,*params,timeout=120,env=dict(os.environ,MKE2FS_CONFIG=str(conf)))
        finally:
            MK = None
        validate_fs(path, size, fs)
        files[part] = path, snapshot(path)
        say("[OK] " + fs + " image and superblock")
    return files


def device(tool, adb=False, wait=False):
    for attempt in range(31 if wait else 1):
        rows = [l.strip() for l in run(tool,"devices").splitlines() if l.strip()]
        if adb and rows and rows[0] == "List of devices attached":
            rows.pop(0)
        if rows or not wait:
            break
        time.sleep(1)
    need(len(rows) == 1, "Expected exactly one " + tool.name + " device, found " + str(len(rows)))
    fields = rows[0].split()
    need(len(fields)==2 and fields[1]==("device" if adb else "fastboot"),
         "Unauthorized, offline, wrong mode or USB driver problem")
    serial = fields[0]
    need(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*",serial)
         and not serial.lower().endswith("._tcp"), "Connect with USB only")
    return serial


def bound(tool, *args, **kw):
    need(SERIAL, "Missing device binding")
    return run(tool, "-s", SERIAL, *args, **kw)


def prop(adb, name):
    return bound(adb, "shell", "getprop", name)


def android(adb):
    global SERIAL
    SERIAL = device(adb, True)
    need(bound(adb, "get-state") == "device", "ADB state mismatch")
    need(bound(adb, "get-serialno") == SERIAL and run(adb, "-d", "get-serialno") == SERIAL,
         "Use an authorized USB ADB connection")
    for key, value in (("ro.product.device","rover"),("ro.build.fingerprint",FP),
                       ("ro.vendor.build.fingerprint",FP),("sys.boot_completed","1")):
        need(prop(adb,key)==value, "Wrong starting firmware or incomplete boot: " + key)


def reply_lines(text):
    # Only a field and an optional, well-formed timing line are expected.
    need(text.isascii() and not re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]",text),"Control character in device reply")
    lines=[s.strip(" \t") for s in re.split(r"\r\n?|\n",text) if s.strip(" \t")]
    if lines and re.fullmatch(r"Finished\.(?: Total time: [0-9]+(?:\.[0-9]+)?s)?",lines[-1]):
        lines.pop()
    return lines


def variable_reply(key,text):
    lines=reply_lines(text)
    message="Missing, mixed or invalid device reply for "+key
    need(len(lines)==1,message)
    pattern=r"(?:\(bootloader\)[ \t]*)?"+re.escape(key)+r":[ \t]*"
    value=r"(0[xX][0-9a-fA-F]+|[0-9]+)" if key.startswith("partition-size:") else r"([A-Za-z0-9_.-]+)"
    match=re.fullmatch(pattern+value,lines[0])
    need(match,message)
    return match[1]


def getvar(fb,key):
    return variable_reply(key,bound(fb,"getvar",key))


POWER_OK="ok"
POWER_EMPTY="empty"
POWER_UNSUPPORTED="unsupported"


def power_reply(code,text):
    """Match exactly one known reply. Mixed errors, ambiguity and silence fail closed."""
    lines=reply_lines(text)
    if code==0 and len(lines)==1:
        m=re.fullmatch(r"(?:\(bootloader\)[ \t]*)?battery-soc-ok:[ \t]*([a-z0-9]*)",lines[0],re.I)
        if m:
            value=m[1].lower()
            need(value in ("yes","1","true",""),"Battery unsafe or unknown. Charge before flashing.")
            return POWER_OK if value else POWER_EMPTY
    if code==1 and lines and lines[-1].lower()=="fastboot: error: command failed":
        lines.pop()
    if code in (0,1) and len(lines)==1 and re.fullmatch(
        r"(?:getvar:battery-soc-ok[ \t]+)?FAILED \(remote: ([\x22']?)"
        r"(?:unknown variable|(?:getvar )?variable not found|unknown command|not supported)"
        r"\1\)",lines[0],re.I):
        return POWER_UNSUPPORTED
    raise Stop("Battery query failed or mixed errors. Check USB and log.")


def check_power(fb):
    state=bound(fb,"getvar","battery-soc-ok")
    if state!=POWER_OK:
        need(state in (POWER_EMPTY,POWER_UNSUPPORTED),"Invalid battery status")
        reason="电量字段为空" if state==POWER_EMPTY else "引导程序不支持电量查询"
        msg=reason+"。请在手表上确认电量至少 70%，无法确认请停止。 Battery: "+state+". Verify 70% manually."
        if MODE=="diagnose":
            warn(msg)
        else:
            say("[CAUTION] "+msg)
    return state


def layout(fb, full):
    need(getvar(fb,"product")=="rover", "Wrong product")
    need(getvar(fb,"unlocked")=="yes", "Bootloader is locked")
    ver = getvar(fb,"version-bootloader")
    need(ver == BOOT or (full and ver == CN_BOOT), "Unsupported bootloader: " + ver)
    power=check_power(fb)
    sizes = {}
    for p in (FULL if full else CLEAN+["boot","dtbo"])+["userdata","cache"]:
        raw = getvar(fb,"partition-size:"+p)
        need(re.fullmatch(r"0[xX][0-9a-fA-F]+|[0-9]+",raw), "Invalid size: "+p)
        n = int(raw,16 if raw.lower().startswith("0x") else 10)
        target = SECTORS[p]*512
        need(n == target, f"Unexpected layout {p}: {n}, expected {target}")
        sizes[p] = n
    say("[OK] Rover bootloader "+ver+" and partition sizes")
    return ver, sizes, power


def clear_input():
    fd=sys.stdin.fileno()
    if os.name=="nt":
        import ctypes,msvcrt
        from ctypes import wintypes
        flush=ctypes.WinDLL("kernel32",use_last_error=True).FlushConsoleInputBuffer
        flush.argtypes=[wintypes.HANDLE]
        flush.restype=wintypes.BOOL
        need(flush(msvcrt.get_osfhandle(fd)),"Cannot clear Windows input. Use a local console.")
    else:
        import termios
        termios.tcflush(fd,termios.TCIFLUSH)


CODES=set()


def confirm(phrase):
    need(sys.stdin.isatty() and sys.stdout.isatty(),"Use an interactive console. Redirected input/output refused.")
    clear_input()
    code=None
    while code is None or code in CODES:
        code=str(100000+secrets.randbelow(900000))
    CODES.add(code)
    expected=phrase+" "+code
    print("Type ["+expected+"] without brackets, Enter alone cancels: ",end="",flush=True)
    if sys.stdin.readline(128)!=expected+"\n":
        raise Cancel()


def rescue():
    path=ROOT/"rescue"/"Rover-Recovery-stock.img"
    safe_path(path.parent,True)
    need(safe_path(path).st_size==33554432 and digest(path)==STOCK,"Bad stock recovery")
    say("[OK] SHA256 stock recovery (rescue only)")

def issue(fb,*args):
    global NEXT
    NEXT=tuple(map(str,args))
    try:
        return bound(fb,*args,timeout=None)
    finally:
        NEXT=None

def warnings(full,ver):
    say("确认时输入方括号内的整行文字和本次六位数字，不含括号。不要预先粘贴。")
    say("WARNING: ALL WATCH DATA WILL BE ERASED. Back up first. Charge to 70% or more.")
    say("确认电量至少 70%、电脑供电稳定、数据已备份。不要断开、休眠、关闭窗口或重锁。")
    say("Fastboot cannot certify battery percentage. Confirm on the watch before starting.")
    if full:
        say("DANGER: EXPERIMENTAL BOOT CHAIN + RADIO FLASH. PERMANENT BRICK POSSIBLE.")
        say("全刷首先写 sbl1，随后改写启动链和基带。中途断电或不兼容可使 Fastboot 永久不可用。")
        say("不适合作为失败后的重试。确认已有本机型完整救援方案。原厂 Recovery 单独无法救砖。")
        if ver==CN_BOOT:
            say("国行 Wear OS 2 跨版本未真机验证。CN Wear OS 2 migration UNTESTED.")
            confirm("UNTESTED CN")
        confirm("RISK PERMANENT BRICK")
    else:
        say("ONLY matching RMRL.240228.002/374 boot, dtbo and firmware. No readback.")
        say("只检查容量，无法识别改动过的内核。仅当 boot、dtbo、基带等来自匹配底版时继续。")
        say("改过内核、混刷或来源不确定请取消。不要改用全刷碰运气。")
        confirm("MATCH 374")
    confirm("POWER 70")


def flash(full):
    global SERIAL, LAST, WRITING
    need(sys.stdin.isatty() and sys.stdout.isatty(), "Interactive terminal required")
    parts = FULL if full else CLEAN
    files = images(parts)
    rescue()
    fb = find_tool("fastboot")
    SERIAL = device(fb)
    ver,sizes,power = layout(fb,full)
    with tempfile.TemporaryDirectory(prefix="Rover113-") as tmp:
        files.update(prepare(fb,Path(tmp),sizes))
        GENERATED.update({p:files[p][0] for p in ("userdata","cache")})
        say("将清空全部手表数据和缓存。Erase ALL user data and cache.")
        say("Target "+ver+" / "+", ".join(parts))
        warnings(full,ver)
        confirm("ERASE ALL ROVER" if full else "ERASE ROVER")
        need(device(fb)==SERIAL and layout(fb,full)==(ver,sizes,power),"Target changed")
        for p in ("userdata","cache"):
            validate_fs(files[p][0],sizes[p]//4096*4096,"f2fs" if p=="userdata" else "ext4")
        for entry in files.values():
            unchanged(entry)
        def write(op,p):
            global LAST, WRITING
            check_stop()
            need(device(fb)==SERIAL,"Target changed or disconnected")
            check_stop()
            unchanged(files[p])
            say(op+" "+p+" ... Do not disconnect.")
            WRITING=True
            args = [op,p] + ([files[p][0]] if op=="flash" else [])
            result = issue(fb,*args)
            need("OKAY" in result,"No OKAY for "+op+" "+p)
            LAST=op+" "+p
            say("[OK] "+LAST)
        say("Writing. Ctrl+C requests a stop AFTER the current command. Do not close this window.")
        with protect_writes():
            for p in parts:
                write("flash",p)
                check_stop()
            for p in ("userdata","cache"):
                write("erase",p)
                check_stop()
                write("flash",p)
                check_stop()
            check_stop()
        check_stop()
        WRITING=False
    say("All writes reported success. Boot not verified. Confirm with fresh REBOOT code or press Enter to stay in Fastboot.")
    try:
        confirm("REBOOT")
    except Cancel:
        say("No reboot requested. Writes already completed.")
        return
    need(device(fb)==SERIAL, "Device changed. No reboot.")
    issue(fb,"reboot")


PACKAGES = """
com.mobvoi.wear.mcuservice.aw com.qualcomm.qti.poweroffalarm com.mobvoi.wear.watchface.p5
com.mobvoi.wear.calculator.aw com.mobvoi.rovr.barometer com.ticpro3.onetap com.mobvoi.wear.breath
com.watchfacestudio.aurora com.watchfacestudio.greattimes com.watchfacestudio.Vitality
com.watchfacestudio.Vitality2 com.mobvoi.ticwear.noisedetect local.rover.theme local.rover.update local.rover.edition
com.google.android.packageinstaller com.google.android.wearable.app com.mobvoi.wear.refsysui
com.mobvoi.ticwear.tts com.ticpro3.watchface.extras
""".split()
OVERLAYS = """
com.mobvoi.wear.system.aw.overlay.sChinese.xxtvrxx233
com.google.android.apps.wearable.settings.overlay.sChineselangpack.xxtvrxx233
com.mobvoi.wear.refsysui.overlay.sChinese.QuickSettingsDialogs.xxtvrxx233
com.mobvoi.wear.privacy.aw.sChinese.translation.xxtvrxx233
local.rover.networkstack.cn_overlay local.rover.power_profile_overlay local.rover.battery_icon_overlay
""".split()
PROPS = {"ro.build.display.id":DISPLAY,"ro.build.id":"RMRL.240228.002", "persist.traced.enable":"0",
         "ro.lmk.thrashing_limit":"30", "ro.ambient.plugged_timeout_min":"1",
         "ro.config.per_app_memcg":"false"}
FILES = ("/system/media/audio/ringtones/Original.ogg", "/system/etc/security/cacerts/01419da9.0",
         "/system/etc/security/cacerts/9591a472.0")
FILES += ("/system/etc/init/rover-keep-recovery.rc","/system/etc/init/rover-edition.rc",
          "/system/etc/permissions/privapp-permissions-rover-theme.xml",
          "/system/etc/rover/sysconfig_cn/cn_google_features.xml")
MODULES = ["RoverPW4_color_"+c+"_"+t for c in "cream green orange pink purple lime cyan red".split()
           for t in ("home","settings")]
MODULES += ["RoverPW4_layout_"+t for t in "notifications quick slider settings flashlight".split()]
MODULES += ["RoverSettingsBootFix","RoverEditionCompanionName"]
FILES += tuple("/system/product/overlay/"+m+".apk" for m in MODULES)
VERSIONS = {"local.rover.theme":"9","local.rover.update":"1131","com.google.android.wearable.app":"790469999"}
PROFILE = "local.rover.power_profile_overlay"
PROFILE_APKS = tuple(d+"/overlay/RoverPowerProfileOverlay.apk" for d in ("/product","/system/product"))
ZRAM_KB = 768*1024
GOOD, BAD, UNSURE = "正常", "有问题", "无法确认"
DENIED = re.compile(r"(?i)permission deni|not allowed|securityexception|not permitted")
CACHE_IMPACT = ("影响：日常使用影响很小，但会妨碍经 Recovery 的系统更新。"
                "这里只核对，不修复。不要为此恢复出厂或重新刷机。")


READ_ONLY = {("getprop",key) for key in list(PROPS)+["ro.product.device","ro.build.fingerprint",
             "ro.vendor.build.fingerprint","sys.boot_completed","vendor.post_boot.parsed"]}
READ_ONLY |= {("pm","path","--user","0",name) for name in PACKAGES}
READ_ONLY |= {("dumpsys","package",name) for name in VERSIONS}
READ_ONLY |= {("ls",p) for p in FILES}
READ_ONLY |= {tuple(x.split()) for x in (
    "cat /proc/meminfo","cat /proc/mounts","cat /sys/block/zram0/comp_algorithm",
    "cat /system/etc/rover-release","settings get global rover_ambient_timeout_migrated",
    "settings get global ambient_plugged_timeout_min","pidof com.mobvoi.wear.mcuservice.aw",
    "cmd overlay list --user 0","cmd overlay dump "+PROFILE,
    "cmd overlay lookup --verbose android android:xml/power_profile")}

def verify():
    """Read-only. An unreadable value is UNSURE, never BAD. Only a value that was read can be BAD."""
    adb = find_tool("adb")
    android(adb)
    found = {GOOD:[], BAD:[], UNSURE:[]}

    def mark(tier, label, note=""):
        found[tier].append(label)
        say("["+tier+"] "+label+("："+note if note else ""))

    def read(cmd):
        """Return (text, "") or (None, reason). A lost connection stops the whole check."""
        try:
            text = bound(adb,"shell",*cmd.split())
        except Stop as exc:
            try:
                same = device(adb,True)==SERIAL
            except Stop:
                same = False
            need(same,"手表连接中断，核对没有做完。请重新连接后再试。这不代表手表有故障。")
            reason = str(exc).partition(" failed:")
            return None, reason[2].strip() if reason[1] else str(exc)
        return (None, text) if DENIED.search(text) else (text, "")

    def judge(label, cmd, test, missing=""):
        """test returns "" when good, a note when bad, or (tier, note).
        missing: the command is known to print nothing when the item does not exist."""
        text, why = read(cmd)
        if missing and not text and not why:
            mark(BAD,label,missing)
        elif not text:
            mark(UNSURE,label,"没有权限读取" if DENIED.search(why) else
                 "读取失败，"+(why.splitlines()[-1][:120] if why else "没有返回内容"))
        else:
            result = test(text)
            tier, note = result if isinstance(result,tuple) else (BAD if result else GOOD, result)
            mark(tier,label,note)
        return text or ""

    def equals(value):
        return lambda a: "" if a==value else "实际为 "+a[:80]+"，应为 "+value

    for key,val in PROPS.items():
        judge(key,"getprop "+key,equals(val),"没有设置，应为 "+val)

    judge("更新基线","cat /system/etc/rover-release",equals("id=1.13"))
    for name,expected in VERSIONS.items():
        def version(text):
            m=re.search(r"(?m)^\s*versionCode=(\d+)\b",text)
            return equals(expected)(m[1]) if m else (UNSURE,"未读到版本号")
        judge(name+" 版本登记","dumpsys package "+name,version)
    def swap(text):
        hit = re.search(r"(?m)^SwapTotal:\s+(\d+) kB\s*$",text)
        if not hit:
            return UNSURE,"/proc/meminfo 里没有 SwapTotal"
        kb = int(hit[1])
        # The swap header takes one page, so a 768 MiB ZRAM shows as 786428 kB.
        return "" if 0 <= ZRAM_KB-kb <= 64 else ("没有启用" if kb==0 else "实际 %d kB，应约 %d kB" % (kb,ZRAM_KB-4))
    judge("ZRAM/swap 容量","cat /proc/meminfo",swap)

    def mounted(mount, fs):
        def test(text):
            rows = [x for x in map(str.split,text.splitlines()) if len(x)>3 and x[1]==mount]
            if not rows:
                return "没有挂载" if re.search(r"(?m)^\S+ / ",text) else (UNSURE,"挂载列表不完整")
            return "" if rows[-1][2]==fs and "rw" in rows[-1][3].split(",") else (
                "挂载为 "+rows[-1][2]+" "+rows[-1][3].split(",")[0]+"，应为 "+fs+" rw")
        return test
    judge("/data","cat /proc/mounts",mounted("/data","f2fs"))
    judge("充电超时迁移标记","settings get global rover_ambient_timeout_migrated",equals("1"))
    timeout = judge("充电息屏时间","settings get global ambient_plugged_timeout_min",
                    lambda a: "" if re.fullmatch(r"-?[0-9]+",a) else "实际为 "+a[:80])
    if timeout=="30":
        warn("充电息屏时间是 30 分钟。如果不是自己设的，请检查。")
    judge("MCU 服务进程","pidof com.mobvoi.wear.mcuservice.aw",
          lambda a: "" if re.fullmatch(r"[1-9]\d*(?:\s+[1-9]\d*)*",a) else (UNSURE,"返回内容无法识别"),"没有运行")

    def builtin(text):
        rows = text.splitlines()
        if all(re.fullmatch(r"package:/(?:system|vendor|product|system_ext)/.+\.apk",l) for l in rows):
            return ""
        if all(re.fullmatch(r"package:/data/app/.+\.apk",l) for l in rows):
            return UNSURE,"正在使用后来安装的更新版，没有核对系统内置版"
        return "路径异常 "+text[:120]
    for name in PACKAGES:
        judge(name,"pm path --user 0 "+name,builtin,"没有安装")

    listing, why = read("cmd overlay list --user 0")
    # The static framework overlay is never listed here, so it is checked with a dump below.
    states = dict((n,s) for s,n in re.findall(r"(?m)^\s*(\[[ x]\]|---)\s+(\S+)\s*$",listing or ""))
    for name in OVERLAYS:
        if name==PROFILE:
            continue
        if not states:
            mark(UNSURE,name,"没有权限读取" if DENIED.search(why) else "读不到覆盖层列表")
        else:
            state = states.get(name,"")
            mark(GOOD if state=="[x]" else BAD,name,
                 {"[x]":"","[ ]":"没有启用","---":"没有建立资源映射"}.get(state,"没有安装"))

    def profile(text):
        got = dict(re.findall(r"(?m)^\s*(m\w+)\.*:[ \t]*(.*?)\s*$",text))
        if got.get("mPackageName")!=PROFILE or not {"mState","mIsEnabled","mBaseCodePath"} <= set(got):
            return UNSURE,"返回内容无法识别"
        if got["mIsEnabled"]!="true" or not got["mState"].startswith("STATE_ENABLED"):
            return "没有启用，"+got["mState"]
        return "" if got["mBaseCodePath"] in PROFILE_APKS else "来源异常 "+got["mBaseCodePath"][:120]
    judge("电量模型覆盖层","cmd overlay dump "+PROFILE,profile,"没有登记")

    def lookup(text):
        if text.splitlines()[-1].strip()!="res/xml/power_profile.xml":
            return "指向 "+text.splitlines()[-1][:120]
        used = re.findall(r"(?m)^\s*(?:Found initial|Overlaid|Found better):\s*(\S+)",text)
        return (UNSURE,"没有显示资源来源") if not used else "" if used[-1]==PROFILE else "实际来自 "+used[-1][:80]
    judge("电量模型实际生效","cmd overlay lookup --verbose android android:xml/power_profile",lookup)

    for path in FILES:
        text, why = read("ls "+path)
        if text==path:
            mark(GOOD,path)
        elif "No such file" in why and not DENIED.search(why):
            mark(BAD,path,"文件不存在")
        else:
            mark(UNSURE,path,"没有权限读取" if DENIED.search(why) else "读取失败")

    # Plain ADB cannot read these on a normal watch. They are listed for honesty and do not affect the exit code.
    unsure = len(found[UNSURE])
    for label,cmd,test in (("ZRAM 压缩算法 LZ4","cat /sys/block/zram0/comp_algorithm",
                            lambda a: "" if "[lz4]" in a.split() else "实际为 "+a[:80]),
                           ("开机优化脚本标记","getprop vendor.post_boot.parsed",equals("1"))):
        text, why = read(cmd)
        if text:
            note = test(text)
            mark(BAD if note else GOOD,label,note)
        else:
            mark(UNSURE,label,"普通 ADB 读不到，这是正常限制，不代表故障")

    say("")
    say("单独核对 /cache")
    totals = {k:list(v) for k,v in found.items()}
    judge("/cache","cat /proc/mounts",mounted("/cache","ext4"))
    cache_ok = len(found[GOOD])>len(totals[GOOD])
    if len(found[BAD])>len(totals[BAD]):
        say(CACHE_IMPACT)

    need(device(adb,True)==SERIAL,"手表已更换，核对结果无效")
    say("")
    say("核对结果（不含 /cache）："+"，".join("%s %d 项" % (k,len(totals[k])) for k in (GOOD,BAD,UNSURE)))
    for tier in (BAD,UNSURE):
        if totals[tier]:
            say(tier+"："+"、".join(totals[tier]))
    if totals[UNSURE]:
        say("“无法确认”只表示没有读到，不代表有故障。")
    say("没有测试 Recovery、LTE 和续航。")
    return 1 if totals[BAD] else 3 if unsure or not cache_ok or WARNINGS else 0


def diagnose():
    global SERIAL
    fb=find_tool("fastboot")
    SERIAL=device(fb)
    failed=[]
    first={}
    for key in ["product","unlocked","version-bootloader"]+["partition-size:"+p for p in SECTORS]:
        try:
            first[key]=getvar(fb,key)
            say(key+" = "+first[key])
        except Stop as exc:
            failed.append(key)
            say("[FAIL] "+str(exc))
    need(not failed,"Missing device information: "+", ".join(failed))
    ver,sizes,_=layout(fb,True)
    need((first["product"],first["unlocked"],first["version-bootloader"])==("rover","yes",ver),
         "Device identity or state changed during diagnostics")
    for part,size in sizes.items():
        raw=first["partition-size:"+part]
        need(int(raw,16 if raw.lower().startswith("0x") else 10)==size,"Device layout changed: "+part)
    need(device(fb)==SERIAL,"Target changed during diagnostics")
    if ver==CN_BOOT:
        say("仅允许实验 flash-all，国行跨版本未真机验证。")
    else:
        say("仅匹配 RMRL.240228.002/374 底版才可 flash-clean。未核对 boot、dtbo 或基带内容。")
    say("Read-only diagnostics complete. No partitions written.")


def offline():
    images(FULL)
    rescue()
    fb=find_tool("fastboot")
    find_tool("adb")
    with tempfile.TemporaryDirectory(prefix="RoverCheck-") as t:
        prepare(fb,Path(t),{p:n*512 for p,n in SECTORS.items()})
    say("[READY OFFLINE] No device queried. Compatibility not checked.")


def main(mode):
    global MODE
    MODE=mode
    try:
        say("Rover 261231V113 / Flash R4 / "+DISPLAY+" / "+mode)
        if mode=="check":
            offline()
        elif mode=="diagnose":
            diagnose()
        elif mode=="verify-adb":
            return verify()
        elif mode in ("flash-all","flash-clean"):
            flash(mode=="flash-all")
        else:
            raise Stop("Unknown mode")
        return 3 if WARNINGS else 0
    except Cancel:
        say("Cancelled before partition writes. Watch may be in Fastboot.")
        return 2
    except (Exception,KeyboardInterrupt) as exc:
        message="[FAIL] "+type(exc).__name__+" "+str(exc)
        try:
            say(message)
        except OSError:
            print(message,file=sys.stderr)
        if WRITING:
            alert="写入可能中断，不要重启、断开或上锁。Potential partial write. Last confirmed: "+(LAST or "none")+". Do NOT reboot, disconnect or relock. Save this log."
            print(alert,file=sys.stderr,flush=True)
            if LOG:
                LOG.write(alert+"\n")
        elif LAST:
            say("Writes completed. Check device state before doing anything else.")
        return 1


if __name__=="__main__":
    if len(sys.argv)!=2 or sys.version_info < (3,9):
        sys.exit("Use a supplied launcher and Python 3.9+.")
    if os.name=="nt" and (not ROOT.drive or ROOT.drive.startswith("\\\\") or len(str(ROOT))>180):
        sys.exit("Use a short local Windows folder, e.g. C:\\Rover. No UNC paths.")
    sys.stdout.reconfigure(errors="replace")
    sys.stderr.reconfigure(errors="replace")
    with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",prefix="Rover113-",
                                     suffix=".log",delete=False) as LOG:
        print("Log:",LOG.name,flush=True)
        sys.exit(main(sys.argv[1]))
