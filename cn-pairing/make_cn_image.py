#!/usr/bin/env python3
"""由 Rover Stock+ 261212 的 system.img 制作“中国版配对”试验镜像。

Build an experimental "China edition pairing" system image for TicWatch Pro 3 LTE (rover)
from the Rover Stock+ 261212 firmware you downloaded yourself.

用法 / Usage:
    python make_cn_image.py <261212 固件 ZIP 或 system.img> <新的输出文件夹>

只在电脑上读写文件，不连接手表。只需要 Python 3.9+，不需要安装其他软件。
It only reads and writes files on this computer. It never talks to a watch.

SPDX-License-Identifier: Apache-2.0
"""
import hashlib
import shutil
import struct
import sys
import zipfile
from pathlib import Path

SYSTEM_IN_ZIP = "images/system.img"
SOURCE_SIZE = 1589845708
SOURCE_SHA256 = "42c24129ba15c6567f9b247b0783e2bc2d191c7b072529c3990eaf9572fea8ce"
# 所有人做出的结果都应相同。
RESULT_SHA256 = "38ecfddabe0cc5d60e1d82a374079d081aa2a9643546a48ccd6a0643da62972a"

CN_NAME = "system-cn.img"
ORIGINAL_NAME = "system-261212-original.img"

SPARSE_MAGIC = 0xED26FF3A
RAW, FILL, DONT_CARE, CRC32 = 0xCAC1, 0xCAC2, 0xCAC3, 0xCAC4


class Problem(Exception):
    """可以直接给使用者看的错误。"""


def same_length(old, new):
    """用空格把 new 补到与 old 一样长，文件大小和文件系统都不用变。"""
    if len(new) > len(old):
        raise ValueError("新内容比原内容长")
    return old, new + b" " * (len(old) - len(new))


# (在展开后的 system 分区中的字节位置, 原内容, 新内容)
EDITS = (
    # /system/etc/prop.default：把两行注释掉，手表就不再指定用 Mobvoi Health 配对，
    # 改认默认的 Wear OS 应用。
    (306721938, b"ro.oem.companion_package=", b"#o.oem.companion_package="),
    (306721987, b"ro.oem.companion_digest=", b"#o.oem.companion_digest="),
    # /system/etc/sysconfig/clockwork.xml：用两个中国版标志替换一段注释，不影响其他设置。
    # 不能加 cn.google.services，那是手机的标志，会让手表的通道停用。
    (310052189,) + same_length(
        b"    <!-- TODO: This is a temporary workaround for allowing GmsCore to receive this broadcast.\n"
        b"         This can be removed once OneTimeInitializer functionality is moved to GmsCore. -->",
        b'    <feature name="cn.google" />\n'
        b'    <feature name="com.google.android.feature.services_updater" />',
    ),
)


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 22), b""):
            digest.update(block)
    return digest.hexdigest()


def raw_ranges(f):
    """读取 Android sparse 镜像，返回 [(分区内起点, 长度, 文件内起点)]，只含普通数据块。"""
    head = f.read(28)
    if len(head) != 28:
        raise Problem("镜像不完整。")
    magic, major, _, head_size, chunk_size, block, total, chunks, _ = struct.unpack("<I4H4I", head)
    if (magic, major, head_size, chunk_size) != (SPARSE_MAGIC, 1, 28, 12) or not block:
        raise Problem("不是受支持的 Android sparse 镜像。")
    ranges, done = [], 0
    for _ in range(chunks):
        raw = f.read(12)
        if len(raw) != 12:
            raise Problem("镜像不完整。")
        kind, _, blocks, size = struct.unpack("<2H2I", raw)
        body = {RAW: blocks * block, FILL: 4, DONT_CARE: 0, CRC32: 4}.get(kind)
        if body is None or size != body + 12:
            raise Problem("镜像结构不正确。")
        if kind == CRC32:
            raise Problem("镜像带有内部校验块，本脚本不支持。")
        if kind == RAW:
            ranges.append((done * block, body, f.tell()))
        f.seek(body, 1)
        done += blocks
    if done != total:
        raise Problem("镜像结构不正确。")
    return ranges


def apply_edits(path, edits):
    """原位等长修改。先核对全部原内容，都相符才开始写。"""
    with open(path, "r+b") as f:
        ranges, jobs = raw_ranges(f), []
        for offset, old, new in edits:
            if len(old) != len(new):
                raise ValueError("只允许等长修改")
            place = [at + offset - start for start, size, at in ranges
                     if start <= offset and offset + len(old) <= start + size]
            if len(place) != 1:
                raise Problem("要修改的位置不在预期的数据块里。")
            f.seek(place[0])
            if f.read(len(old)) != old:
                raise Problem("原内容与预期不符，没有修改。")
            jobs.append((place[0], new))
        for at, new in jobs:
            f.seek(at)
            f.write(new)


def copy_source(source, dest):
    if zipfile.is_zipfile(source):
        with zipfile.ZipFile(source) as z:
            try:
                info = z.getinfo(SYSTEM_IN_ZIP)
            except KeyError:
                raise Problem("ZIP 里没有 images/system.img，请使用 261212 固件包，不是刷机脚本包。")
            if info.file_size != SOURCE_SIZE:
                raise Problem("ZIP 里的 system.img 大小不对，不是 261212。")
            with z.open(info) as a, open(dest, "xb") as b:
                shutil.copyfileobj(a, b, 1 << 22)
    else:
        if source.stat().st_size != SOURCE_SIZE:
            raise Problem("文件大小不对，不是 261212 的 system.img。")
        with open(source, "rb") as a, open(dest, "xb") as b:
            shutil.copyfileobj(a, b, 1 << 22)


def build(source, out):
    source, out = Path(source), Path(out)
    if not source.is_file():
        raise Problem("找不到输入文件：%s" % source)
    if out.exists():
        raise Problem("输出文件夹已经存在，请换一个新名字：%s" % out)
    parent = out.absolute().parent
    if not parent.is_dir():
        raise Problem("上一级文件夹不存在：%s" % parent)
    if shutil.disk_usage(parent).free < SOURCE_SIZE * 2 + (1 << 28):
        raise Problem("磁盘空间不足，至少需要约 3.5 GB。")
    out.mkdir()
    try:
        original, result = out / ORIGINAL_NAME, out / CN_NAME
        print("[1/3] 取出并核对原版 system.img")
        copy_source(source, original)
        if sha256(original) != SOURCE_SHA256:
            raise Problem("system.img 的 SHA-256 不符。请重新下载 261212，不要使用改过的固件。")
        print("[2/3] 制作中国版 system.img")
        shutil.copyfile(original, result)
        apply_edits(result, EDITS)
        print("[3/3] 核对结果")
        if sha256(result) != RESULT_SHA256:
            raise Problem("结果的 SHA-256 与预期不同，不要刷入。")
        (out / "SHA256SUMS.txt").write_text(
            "%s  %s\n%s  %s\n" % (RESULT_SHA256, CN_NAME, SOURCE_SHA256, ORIGINAL_NAME), encoding="ascii")
    except BaseException:
        shutil.rmtree(out, ignore_errors=True)   # 只删本次新建的文件夹
        raise
    return result, original


def main(args):
    if len(args) != 2:
        print(__doc__)
        return 2
    try:
        result, original = build(*args)
    except (Problem, OSError, zipfile.BadZipFile) as e:
        print("[失败] %s\n没有留下可刷写的文件。" % e)
        return 1
    print("\n[完成]\n试验镜像：%s\n恢复镜像：%s\n刷入前请先读完 README.md。" % (result, original))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")   # 旧版 Windows 终端缺字时不中断
    sys.exit(main(sys.argv[1:]))
