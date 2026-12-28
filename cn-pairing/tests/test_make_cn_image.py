"""不需要固件的自测：python -B -m unittest discover -s tests"""
import contextlib
import io
import struct
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import make_cn_image as m

BLOCK = 4096


def sparse(*chunks):
    """chunks: ("raw", 数据) | ("fill", 块数) | ("skip", 块数) | ("crc",)"""
    body, total = b"", 0
    for c in chunks:
        if c[0] == "raw":
            n, kind, data = len(c[1]) // BLOCK, m.RAW, c[1]
        elif c[0] == "fill":
            n, kind, data = c[1], m.FILL, b"\0" * 4
        elif c[0] == "skip":
            n, kind, data = c[1], m.DONT_CARE, b""
        else:
            n, kind, data = 0, m.CRC32, b"\0" * 4
        body += struct.pack("<2H2I", kind, 0, n, 12 + len(data)) + data
        total += n
    return struct.pack("<I4H4I", m.SPARSE_MAGIC, 1, 0, 28, 12, BLOCK, total, len(chunks), 0) + body


class Case(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.dir = Path(t.name)

    def image(self, data):
        p = self.dir / "system.img"
        p.write_bytes(data)
        return p


class EditTests(Case):
    def setUp(self):
        super().setUp()
        self.data = b"A" * 100 + b"old-text" + b"B" * (BLOCK - 108)
        self.good = sparse(("raw", b"X" * BLOCK), ("fill", 2), ("skip", 1), ("raw", self.data))
        self.at = 4 * BLOCK + 100

    def test_changes_only_the_target(self):
        p = self.image(self.good)
        m.apply_edits(p, [(self.at, b"old-text", b"new-text")])
        self.assertEqual(p.read_bytes(), self.good.replace(b"old-text", b"new-text"))

    def refuse(self, data, edits):
        p = self.image(data)
        with self.assertRaises(m.Problem):
            m.apply_edits(p, edits)
        self.assertEqual(p.read_bytes(), data)

    def test_one_mismatch_stops_every_edit(self):
        self.refuse(self.good, [(self.at, b"old-text", b"new-text"), (0, b"YY", b"ZZ")])

    def test_target_outside_raw_data(self):
        for at in (BLOCK, 3 * BLOCK, 9 * BLOCK, BLOCK - 1):
            self.refuse(self.good, [(at, b"\0\0", b"ZZ")])

    def test_bad_images(self):
        for data in (b"", b"\0" * 64, self.good[:-1][:40], sparse(("raw", self.data), ("crc",))):
            self.refuse(data, [(100, b"old-text", b"new-text")])

    def test_length_must_match(self):
        with self.assertRaises(ValueError):
            m.apply_edits(self.image(self.good), [(self.at, b"old-text", b"new")])
        with self.assertRaises(ValueError):
            m.same_length(b"a", b"bb")


class PlannedEditTests(unittest.TestCase):
    def test_equal_length_and_no_phone_flag(self):
        for _, old, new in m.EDITS:
            self.assertEqual(len(old), len(new))
            self.assertNotIn(b"cn.google.services", new)

    def test_features(self):
        root = ElementTree.fromstring(b"<config>" + m.EDITS[2][2] + b"</config>")
        self.assertEqual([x.get("name") for x in root.iter("feature")],
                         ["cn.google", "com.google.android.feature.services_updater"])

    def test_properties_become_comments(self):
        for _, old, new in m.EDITS[:2]:
            self.assertEqual(b"#" + old[1:], new)


class BuildTests(Case):
    """用小镜像代替固件，走完整流程。"""

    def setUp(self):
        super().setUp()
        self.src = sparse(("raw", b"old!" + b"C" * (BLOCK - 4)))
        want = self.src.replace(b"old!", b"new!")
        import hashlib
        for k, v in dict(SOURCE_SIZE=len(self.src), SOURCE_SHA256=hashlib.sha256(self.src).hexdigest(),
                         RESULT_SHA256=hashlib.sha256(want).hexdigest(), EDITS=((0, b"old!", b"new!"),)).items():
            p = mock.patch.object(m, k, v)
            p.start()
            self.addCleanup(p.stop)
        self.want, self.out = want, self.dir / "out"

    def run_main(self, source):
        with contextlib.redirect_stdout(io.StringIO()) as s:
            return m.main([str(source), str(self.out)]), s.getvalue()

    def zip(self, name, data):
        p = self.dir / "firmware.zip"
        with zipfile.ZipFile(p, "w") as z:
            z.writestr(name, data)
        return p

    def check_good(self, source):
        self.assertEqual(self.run_main(source)[0], 0)
        self.assertEqual((self.out / m.CN_NAME).read_bytes(), self.want)
        self.assertEqual((self.out / m.ORIGINAL_NAME).read_bytes(), self.src)
        self.assertEqual(len(list(self.out.iterdir())), 3)

    def test_from_image(self):
        self.check_good(self.image(self.src))

    def test_from_zip(self):
        self.check_good(self.zip(m.SYSTEM_IN_ZIP, self.src))

    def test_refuses_and_leaves_nothing(self):
        bad = self.src[:-1] + b"D"
        for source in (self.dir / "missing", self.image(bad), self.zip(m.SYSTEM_IN_ZIP, bad),
                       self.zip("other", self.src), self.zip(m.SYSTEM_IN_ZIP, self.src + b"D")):
            self.assertEqual(self.run_main(source)[0], 1)
            self.assertFalse(self.out.exists())

    def test_unexpected_result_is_removed(self):
        with mock.patch.object(m, "RESULT_SHA256", "0" * 64):
            self.assertEqual(self.run_main(self.image(self.src))[0], 1)
        self.assertFalse(self.out.exists())

    def test_never_overwrites(self):
        self.out.mkdir()
        (self.out / "mine.txt").write_text("keep")
        self.assertEqual(self.run_main(self.image(self.src))[0], 1)
        self.assertEqual((self.out / "mine.txt").read_text(), "keep")


if __name__ == "__main__":
    unittest.main()
