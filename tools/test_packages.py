# SPDX-License-Identifier: MIT
import contextlib
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest
import zipfile

import packages


class Packages(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.src, self.out = self.root / "src", self.root / "dist"
        index = json.loads((packages.ROOT / "index.json").read_bytes())
        self.profile = dict(index["profiles"][0], packages=[])
        self.index = {"schema": 1, "profiles": [self.profile]}
        self.dir = self.src / "linux-amd64" / self.profile["id"]
        self.docs = self.dir / "Notices"
        self.docs.mkdir(parents=True)
        (self.docs / "License.txt").write_text("Fixture", encoding="utf-8")
        self.lib = self.dir / packages.LIBRARIES["linux"]
        self.lib.write_bytes(b"\x7fELF\x02\x01" + bytes(10) + b"\x03\x00\x3e\x00" + bytes(108))

        self.windows = self.src / "windows-amd64" / self.profile["id"]
        shutil.copytree(self.docs, self.windows / "Notices")
        pe = bytearray(128)
        pe[:2], pe[60:64] = b"MZ", (64).to_bytes(4, "little")
        pe[64:70], pe[87:90] = b"PE\0\0\x64\x86", b"\x20\x0b\x02"
        (self.windows / packages.LIBRARIES["windows"]).write_bytes(pe)

    def build(self, out=None, release="gc-1"):
        with contextlib.redirect_stdout(io.StringIO()):
            packages.build(self.index, release, self.src, out or self.out)

    def test_missing_platform(self):
        for system in ("windows", "linux"):
            directory = self.src / (system + "-amd64")
            directory.rename(self.src / "absent")
            with self.assertRaisesRegex(ValueError, "missing " + system):
                self.build()
            self.assertFalse(self.out.exists())
            (self.src / "absent").rename(directory)

    def test_missing_platform_in_index(self):
        self.build()
        self.profile["packages"].pop()
        with self.assertRaisesRegex(ValueError, "missing windows"):
            packages.check(self.index, "gc-1", self.out)

    def test_source_bundle_matches_both_targets(self):
        self.build()
        name = self.profile["id"]
        spec = dict(profile=name, original_dll_sha256=self.profile["original_dll_sha256"][0])
        for system in packages.LIBRARIES:
            spec[system] = dict(units=["unit.cpp"])
            with zipfile.ZipFile(self.out / f"{name}-source.zip", "w") as archive:
                archive.writestr(f"{name}/sources.json", json.dumps(spec))
                for target in packages.LIBRARIES.keys() & spec.keys():
                    archive.writestr(f"{name}/{target}/unit.cpp", "int value;")
            if system == "linux":
                with self.assertRaisesRegex(ValueError, "Missing windows sources"):
                    packages.check(self.index, "gc-1", self.out)
        with contextlib.redirect_stdout(io.StringIO()):
            packages.check(self.index, "gc-1", self.out)

    def test_round_trip(self):
        self.build()
        other = self.root / "repeat"
        self.build(other)
        self.assertEqual([p["os"] for p in self.profile["packages"]], ["linux", "windows"])
        for obj in self.out.iterdir():
            self.assertEqual(obj.read_bytes(), (other / obj.name).read_bytes())
        self.assertEqual(json.loads((self.out / "index.json").read_bytes()), self.index)
        archive = next(self.out.glob("*-linux-amd64.zip"))
        with zipfile.ZipFile(archive) as z:
            self.assertEqual(z.namelist(), ["GameCore.json", "Assets/" + self.lib.name, "Notices/License.txt"])
            self.assertEqual(z.read("Assets/" + self.lib.name), self.lib.read_bytes())
        blob = archive.read_bytes()
        archive.write_bytes(blob[:-1] + bytes([blob[-1] ^ 1]))
        with self.assertRaisesRegex(ValueError, "Wrong archive"):
            packages.check(self.index, "gc-1", self.out)

    def test_rebuild_keeps_approval_for_identical_zip(self):
        self.build()
        first, windows = self.profile["packages"]
        first["signature"] = "ab" * 64
        repeated = self.root / "repeat"
        self.build(repeated)
        self.assertEqual(self.profile["packages"], [first, windows])
        archive = next(self.out.glob("*-linux-amd64.zip"))
        self.assertEqual(archive.read_bytes(), (repeated / archive.name).read_bytes())
        (self.docs / "License.txt").write_text("Updated", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            self.build(self.root / "changed")
        self.profile["packages"] = [first, windows]
        self.build(self.root / "later", release="gc-2")
        self.assertNotIn("signature", self.profile["packages"][-1])

    def test_approval_shape(self):
        self.build()
        item = self.profile["packages"][0]
        for invalid in ("", "FF" * 64, "ab" * 63, 42, None):
            item["signature"] = invalid
            with self.assertRaisesRegex(ValueError, "signature"):
                packages.validate(self.index)

    def test_reject_excess_notices(self):
        for i in range(62):
            (self.docs / f"License{i}.txt").write_text("Notice", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "entry count"):
            self.build()

    def test_notice_only_release(self):
        self.build()
        first = self.profile["packages"][0]
        (self.docs / "License.txt").write_text("Corrected notice", encoding="utf-8")
        second_dir = self.root / "second"
        self.build(second_dir, release="gc-2")
        old, new = [p for p in self.profile["packages"] if p["os"] == "linux"]
        self.assertEqual(old, first)
        self.assertEqual((old["release"], new["release"]), ("gc-1", "gc-2"))
        self.assertEqual(old["library_sha256"], new["library_sha256"])
        self.assertNotEqual(old["sha256"], new["sha256"])
        for entry, folder in [(old, self.out), (new, second_dir)]:
            packages.verify(self.profile, entry, folder)

    def test_reject_same_release_collision(self):
        self.build()
        pkg = self.profile["packages"][0]
        for image in [pkg["library_sha256"], "f" * 64]:
            self.profile["packages"] = [pkg, dict(pkg, library_sha256=image)]
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                packages.validate(self.index)

    def test_platform(self):
        with self.assertRaisesRegex(ValueError, "DLL"):
            packages.check_library(self.lib.read_bytes(), "windows")
        self.lib.write_bytes(self.lib.read_bytes().replace(b"\x3e", b"\xb7"))
        with self.assertRaisesRegex(ValueError, "ELF"):
            self.build()

    def test_wrong_profile(self):
        self.build()
        self.profile["abi"] += 1
        with self.assertRaisesRegex(ValueError, "ABI"):
            packages.validate(self.index)
        self.profile["abi"] -= 1
        self.profile["version"] += ".1"
        with self.assertRaisesRegex(ValueError, "manifest"):
            packages.check(self.index, "gc-1", self.out)

    def test_reject_extra_sources(self):
        (self.docs / "game.cpp").write_text("fixture", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "notice"):
            self.build()

    def test_reject_duplicate_dll(self):
        self.index["profiles"].append(dict(self.profile, id="other"))
        with self.assertRaisesRegex(ValueError, "duplicate original"):
            packages.validate(self.index)


if __name__ == "__main__":
    unittest.main()
