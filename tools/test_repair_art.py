# SPDX-License-Identifier: MIT
import contextlib
from hashlib import sha256
import io
from pathlib import Path
import struct
import tempfile
import unittest

import repair_art as art


class ArtPack(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

    def test_round_trip(self):
        expected = {"art/a.dds": b"ONE", "art/group/test.nif": b"TWO!", "art/group/b.dds": b"TEST 3"}
        result = art.archive(expected)
        self.assertEqual(result, art.archive(dict(reversed(list(expected.items())))))
        self.assertEqual(result[:9], b"\x04\x00\x00\x00FPK_\x01")
        stream = io.BytesIO(result)
        rows = list(art.entries(stream, len(result)))
        self.assertEqual(len(rows), len(expected))
        for name, pos, size in rows:
            self.assertEqual(pos % 4, 0)
            self.assertGreaterEqual(pos, stream.tell())
            self.assertEqual(result[pos:pos + size], expected[name])
        (self.root / "art0.FPK").write_bytes(result)
        digests = {name: sha256(value).hexdigest() for name, value in expected.items()}
        self.assertEqual(art.packed(self.root, digests, set()), expected)
        with self.assertRaisesRegex(ValueError, "already supplied"):
            art.packed(self.root, {}, {"art/a.dds"})

    def test_fail_closed(self):
        key = "art/first/x.dds"
        expected = {key: sha256(b"ok").hexdigest()}
        source = art.archive({key: b"ok"})
        path = self.root / "first.fpk"
        for data in (b"", source[:12], source[:-4], b"\x04" + bytes(8), struct.pack("<II", 2, 0xffffffff),
                     art.archive({key: b"no"}), art.archive({"other/first/x.dds": b"ok"})):
            with self.subTest(data=data):
                path.write_bytes(data)
                with self.assertRaises(ValueError):
                    art.packed(self.root, expected, set())
        path.write_bytes(source)
        (self.root / "second.FPK").write_bytes(source)
        with self.assertRaisesRegex(ValueError, "Ambiguous"):
            art.packed(self.root, expected, set())
        self.assertFalse((self.root / art.PACK).exists())

    def test_casing_and_local_changes(self):
        target = self.root / "ART/Units/Body/Skin.DDS"
        target.parent.mkdir(parents=True)
        target.write_bytes(b"custom")
        with self.assertRaisesRegex(ValueError, "Existing loose art"):
            art.packed(self.root, {}, {"art/units/body/skin.dds"})
        with self.assertRaisesRegex(ValueError, "Select the mod"):
            art.prepare(self.root)
        (self.root / "Assets").mkdir()
        (self.root / "Assets/CvGameCoreDLL.dll").write_bytes(b"other version")
        with self.assertRaisesRegex(ValueError, "Expected Caveman"):
            art.prepare(self.root)
        (self.root / "Assets/BonasusGameCore.source").write_bytes(b"other source")
        with self.assertRaisesRegex(ValueError, "source receipt"):
            art.prepare(self.root)
        self.assertEqual(target.read_bytes(), b"custom")

    def test_additive_install(self):
        original = self.root / "Mod.FPK"
        original.write_bytes(b"existing")
        with contextlib.redirect_stdout(io.StringIO()):
            art.save(self.root, b"fix", False)
            self.assertEqual(list(self.root.iterdir()), [original])
            art.save(self.root, b"fix", True)
            art.save(self.root, b"fix", True)
            with self.assertRaisesRegex(ValueError, "Different file"):
                art.save(self.root, b"new", True)
        self.assertEqual((self.root / art.PACK).read_bytes(), b"fix")
        self.assertEqual(original.read_bytes(), b"existing")

    def test_shield(self):
        header = bytes(84) + b"DXT3" + bytes(40)
        shield = header + bytes(5488)
        rank = header + bytes([1]) * 5488
        data = art.rank_five(shield, rank)
        self.assertEqual(data[:128], header)
        self.assertEqual(len(data), len(shield))
        self.assertEqual(data[128 + 16 * 16 * 4:4224], shield[128 + 16 * 16 * 4:4224])
        self.assertNotEqual(data[128:4224], shield[128:4224])
        for offset in range(128, len(data), 16):
            self.assertEqual(data[offset:offset+8], shield[offset:offset+8])
        with self.assertRaises(ValueError):
            art.rank_five(shield, rank[:-1])


if __name__ == "__main__":
    unittest.main()
